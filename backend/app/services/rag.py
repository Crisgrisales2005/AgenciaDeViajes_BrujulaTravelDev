import asyncio
from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId

from app.config import settings
from app.models.busqueda import FiltrosBusqueda
from app.models.rag import ConsultaRag, Fuente, RespuestaRag
from app.repository.chunks import ChunkRepository
from app.repository.guias import GuiaRepository
from app.repository.usuarios import UsuarioRepository
from app.services.busqueda import filtro_vectorial
from app.services.embeddings import Incrustador, IncrustadorMiniLM
from app.services.errors import ConsultaInvalida
from app.services.llm import Generador, GeneradorGroq

SIN_INFORMACION_ES = "No tengo información sobre ese tema en las guías."
SIN_INFORMACION_EN = "I don't have information about that topic in the guides."
_MARCAS_ES = set("áéíóúüñ¿¡")
_PALABRAS_ES = {"que", "qué", "como", "cómo", "para", "por", "con", "una", "las", "los", "del", "sobre"}
_FILTROS_PERMITIDOS = {"idioma", "etiquetas"}


class Pedido:
    def __init__(
        self,
        pregunta: str,
        idioma: str | None,
        etiquetas: list[str] | None,
        usuario_id: ObjectId | None,
    ) -> None:
        self.pregunta = pregunta
        self.idioma = idioma
        self.etiquetas = etiquetas
        self.usuario_id = usuario_id


def en_espanol(pregunta: str) -> bool:
    if any(marca in pregunta.lower() for marca in _MARCAS_ES):
        return True
    palabras = {palabra.strip(".,;:!?¿¡").lower() for palabra in pregunta.split()}
    return bool(palabras & _PALABRAS_ES)


def _texto(valor: Any) -> str | None:
    if not isinstance(valor, str):
        return None
    limpio = valor.strip()
    return limpio or None


def normalizar(cuerpo: ConsultaRag) -> Pedido:
    pregunta = cuerpo.pregunta.strip()
    if not pregunta:
        raise ConsultaInvalida("La pregunta no puede estar vacía.")

    filtros = cuerpo.filtros or {}
    desconocidos = set(filtros) - _FILTROS_PERMITIDOS
    if desconocidos:
        raise ConsultaInvalida("En el asistente solo se puede filtrar por idioma y etiquetas.")
    idioma = _texto(filtros.get("idioma")) if "idioma" in filtros else None
    if "idioma" in filtros and idioma is None and filtros.get("idioma") not in (None, ""):
        raise ConsultaInvalida("El idioma tiene que ser un texto.")
    etiquetas_crudas = filtros.get("etiquetas")
    etiquetas: list[str] | None = None
    if etiquetas_crudas not in (None, []):
        if not isinstance(etiquetas_crudas, list) or not all(isinstance(item, str) for item in etiquetas_crudas):
            raise ConsultaInvalida("Las etiquetas tienen que ser una lista de textos.")
        etiquetas = [item.strip() for item in etiquetas_crudas if item.strip()] or None

    usuario_id = None
    if cuerpo.usuario_id and cuerpo.usuario_id.strip():
        try:
            usuario_id = ObjectId(cuerpo.usuario_id.strip())
        except (InvalidId, TypeError) as error:
            raise ConsultaInvalida("El usuario no es un ObjectId válido.") from error
    return Pedido(pregunta, idioma, etiquetas, usuario_id)


def filtro_rag(idioma: str | None, etiquetas: list[str] | None) -> dict[str, Any]:
    """La estrategia configurada más idioma y etiquetas. Así el mismo pasaje no entra dos veces."""
    estrategia = settings.rag_estrategia
    return filtro_vectorial(
        FiltrosBusqueda(idioma=idioma, etiquetas=etiquetas, estrategia=estrategia)
    ) or {"estrategia_chunking": estrategia}


def _fuentes(fragmentos: list[dict[str, Any]], titulos: dict[ObjectId, str]) -> list[Fuente]:
    fuentes: list[Fuente] = []
    for fragmento in fragmentos:
        metadatos = fragmento.get("metadatos") or {}
        doc_id = metadatos.get("doc_id")
        guia = titulos.get(doc_id) if doc_id is not None else None
        if not guia and doc_id is not None:
            guia = str(doc_id)
        fuentes.append(
            Fuente(
                guia=guia or "",
                destino=str(metadatos.get("destino_nombre") or ""),
                fragmento=str(fragmento.get("texto") or ""),
            )
        )
    return fuentes


async def responder(
    cuerpo: ConsultaRag,
    incrustador: Incrustador | None = None,
    generador: Generador | None = None,
) -> RespuestaRag:
    pedido = normalizar(cuerpo)
    modelo = incrustador or IncrustadorMiniLM()
    vectores = await asyncio.to_thread(modelo.incrustar, [pedido.pregunta])
    if len(vectores) != 1:
        raise ValueError("El incrustador no devolvió el vector de la pregunta.")
    fragmentos = await ChunkRepository.buscar_similares(
        vectores[0],
        settings.rag_contexto,
        filtro_rag(pedido.idioma, pedido.etiquetas),
    )
    utiles = [fragmento for fragmento in fragmentos if float(fragmento["puntaje"]) >= settings.rag_umbral]
    if not utiles:
        respuesta = SIN_INFORMACION_ES if en_espanol(pedido.pregunta) else SIN_INFORMACION_EN
        fuentes: list[Fuente] = []
    else:
        modelo_lenguaje = generador or GeneradorGroq()
        respuesta = modelo_lenguaje.generar(pedido.pregunta, [str(fragmento.get("texto") or "") for fragmento in utiles])
        doc_ids = [
            fragmento["metadatos"]["doc_id"]
            for fragmento in utiles
            if (fragmento.get("metadatos") or {}).get("doc_id") is not None
        ]
        fuentes = _fuentes(utiles, await GuiaRepository.titulos_de(doc_ids))

    if pedido.usuario_id is not None:
        await UsuarioRepository.agregar_historial(
            pedido.usuario_id,
            pedido.pregunta,
            respuesta,
            datetime.now(timezone.utc),
        )
    return RespuestaRag(respuesta=respuesta, fuentes=fuentes)
