import asyncio
from datetime import date, datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId

from app.models.busqueda import (
    ConsultaBusqueda,
    FiltrosBusqueda,
    MetadatosResultado,
    RespuestaBusqueda,
    ResultadoBusqueda,
)
from app.repository.chunks import ChunkRepository
from app.repository.guias import GuiaRepository
from app.repository.imagenes import ImagenRepository
from app.services.embeddings import Incrustador, IncrustadorCLIP, IncrustadorMiniLM
from app.services.errors import ConsultaInvalida

ESTRATEGIAS = ("fixed-size", "sentence-aware")


class Pedido:
    def __init__(self, consulta: str, modo: str, limite: int, filtros: FiltrosBusqueda) -> None:
        self.consulta = consulta
        self.modo = modo
        self.limite = limite
        self.filtros = filtros


def _texto(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpio = valor.strip()
    return limpio or None


def _limpiar(filtros: FiltrosBusqueda) -> FiltrosBusqueda:
    etiquetas = [etiqueta.strip() for etiqueta in filtros.etiquetas or [] if etiqueta and etiqueta.strip()]
    return FiltrosBusqueda(
        idioma=_texto(filtros.idioma),
        fecha_desde=filtros.fecha_desde,
        fecha_hasta=filtros.fecha_hasta,
        etiquetas=etiquetas or None,
        destino_id=_texto(filtros.destino_id),
        estrategia=_texto(filtros.estrategia),
    )


def _tiene_filtros_de_chunk(filtros: FiltrosBusqueda) -> bool:
    return any(
        (
            filtros.fecha_desde,
            filtros.fecha_hasta,
            filtros.etiquetas,
            filtros.destino_id,
            filtros.estrategia,
        )
    )


def _tiene_algun_filtro(filtros: FiltrosBusqueda) -> bool:
    return bool(filtros.idioma) or _tiene_filtros_de_chunk(filtros)


def normalizar(cuerpo: ConsultaBusqueda) -> Pedido:
    """Deja la consulta lista o rechaza lo que el contrato no acepta."""
    consulta = cuerpo.consulta.strip()
    if not consulta:
        raise ConsultaInvalida("La consulta no puede estar vacía.")
    if not 1 <= cuerpo.limite <= 50:
        raise ConsultaInvalida("El límite tiene que estar entre 1 y 50.")

    filtros = _limpiar(cuerpo.filtros or FiltrosBusqueda())
    if cuerpo.modo == "imagen" and _tiene_algun_filtro(filtros):
        raise ConsultaInvalida("En modo imagen no se pueden usar filtros.")
    if cuerpo.modo == "texto" and _tiene_filtros_de_chunk(filtros):
        raise ConsultaInvalida("En modo texto solo se puede filtrar por idioma.")
    if filtros.fecha_desde and filtros.fecha_hasta and filtros.fecha_desde > filtros.fecha_hasta:
        raise ConsultaInvalida("La fecha desde no puede ser posterior a la fecha hasta.")
    if filtros.estrategia is not None and filtros.estrategia not in ESTRATEGIAS:
        raise ConsultaInvalida("La estrategia tiene que ser fixed-size o sentence-aware.")
    if filtros.destino_id:
        try:
            ObjectId(filtros.destino_id)
        except (InvalidId, TypeError) as error:
            raise ConsultaInvalida("El destino no es un ObjectId válido.") from error
    return Pedido(consulta, cuerpo.modo, cuerpo.limite, filtros)


def _inicio(dia: date) -> datetime:
    return datetime(dia.year, dia.month, dia.day, tzinfo=timezone.utc)


def _fin(dia: date) -> datetime:
    # Milisegundos: un microsegundo de más redondea al día siguiente en BSON.
    return datetime(dia.year, dia.month, dia.day, 23, 59, 59, 999000, tzinfo=timezone.utc)


def filtro_vectorial(filtros: FiltrosBusqueda | None) -> dict[str, Any] | None:
    """AND de los filtros presentes. Sin filtros no hay prefiltro."""
    if filtros is None:
        return None
    condiciones: list[dict[str, Any]] = []
    if filtros.idioma:
        condiciones.append({"metadatos.idioma": filtros.idioma})
    rango: dict[str, datetime] = {}
    if filtros.fecha_desde is not None:
        rango["$gte"] = _inicio(filtros.fecha_desde)
    if filtros.fecha_hasta is not None:
        rango["$lte"] = _fin(filtros.fecha_hasta)
    if rango:
        condiciones.append({"metadatos.fecha": rango})
    for etiqueta in filtros.etiquetas or []:
        if etiqueta:
            condiciones.append({"metadatos.etiquetas": etiqueta})
    if filtros.destino_id:
        condiciones.append({"metadatos.destino_id": ObjectId(filtros.destino_id)})
    if filtros.estrategia:
        condiciones.append({"estrategia_chunking": filtros.estrategia})
    if not condiciones:
        return None
    if len(condiciones) == 1:
        return condiciones[0]
    return {"$and": condiciones}


def _fecha_publica(valor: Any) -> date | None:
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    return None


def _id_publico(valor: Any) -> str | None:
    if valor is None:
        return None
    return str(valor)


def metadatos_publicos(datos: dict[str, Any]) -> MetadatosResultado:
    etiquetas = datos.get("etiquetas")
    return MetadatosResultado(
        idioma=datos.get("idioma"),
        fecha=_fecha_publica(datos.get("fecha")),
        etiquetas=list(etiquetas) if etiquetas is not None else None,
        destino_id=_id_publico(datos.get("destino_id")),
        destino_nombre=datos.get("destino_nombre"),
        estrategia_chunking=datos.get("estrategia_chunking"),
        doc_id=_id_publico(datos.get("doc_id")),
    )


def _desde_chunk(documento: dict[str, Any]) -> ResultadoBusqueda:
    return ResultadoBusqueda(
        puntaje=float(documento["puntaje"]),
        texto=str(documento.get("texto") or ""),
        metadatos=metadatos_publicos(documento.get("metadatos") or {}),
    )


def _desde_guia(documento: dict[str, Any]) -> ResultadoBusqueda:
    return ResultadoBusqueda(
        puntaje=float(documento["score"]),
        texto=str(documento.get("contenido") or ""),
        metadatos=metadatos_publicos(
            {
                "idioma": documento.get("idioma"),
                "fecha": documento.get("fecha"),
                "etiquetas": documento.get("etiquetas"),
                "destino_id": documento.get("destino_id"),
                "destino_nombre": documento.get("destino_nombre"),
                "doc_id": documento.get("_id"),
            }
        ),
    )


def _ordenar(resultados: list[ResultadoBusqueda]) -> list[ResultadoBusqueda]:
    return sorted(resultados, key=lambda item: item.puntaje, reverse=True)


def _desde_imagen(documento: dict[str, Any], miniatura: str | None) -> ResultadoBusqueda:
    return ResultadoBusqueda(
        puntaje=float(documento["puntaje"]),
        url=documento.get("url"),
        miniatura=miniatura,
        pie=documento.get("pie"),
    )


async def _resultados_de_imagenes(vector: list[float], limite: int) -> RespuestaBusqueda:
    documentos = await ImagenRepository.buscar_similares(vector, limite)
    miniaturas = await GuiaRepository.miniaturas_de(
        [documento["guia_id"] for documento in documentos if documento.get("guia_id") is not None]
    )
    resultados = [
        _desde_imagen(documento, miniaturas.get(documento.get("_id")))
        for documento in documentos
    ]
    return RespuestaBusqueda(resultados=_ordenar(resultados))


async def _buscar_imagenes(pedido: Pedido) -> RespuestaBusqueda:
    # En otro hilo: codificar ocupa la CPU y, si el modelo aún está cargando, tarda segundos.
    vector = await asyncio.to_thread(IncrustadorCLIP().incrustar_texto, pedido.consulta)
    return await _resultados_de_imagenes(vector, pedido.limite)


async def buscar_por_imagen(contenido: bytes) -> RespuestaBusqueda:
    """Compara una foto subida con las imágenes de las guías. No guarda el archivo."""
    if not contenido:
        raise ConsultaInvalida("La imagen no puede estar vacía.")
    try:
        vector = await asyncio.to_thread(IncrustadorCLIP().incrustar_imagen, contenido)
    except Exception as error:
        raise ConsultaInvalida("No se pudo leer la imagen.") from error
    return await _resultados_de_imagenes(vector, 5)


async def buscar(
    cuerpo: ConsultaBusqueda,
    incrustador: Incrustador | None = None,
) -> RespuestaBusqueda:
    pedido = normalizar(cuerpo)
    if pedido.modo == "imagen":
        return await _buscar_imagenes(pedido)
    if pedido.modo == "texto":
        documentos = await GuiaRepository.buscar_texto(
            pedido.consulta,
            pedido.limite,
            pedido.filtros.idioma,
        )
        return RespuestaBusqueda(resultados=_ordenar([_desde_guia(documento) for documento in documentos]))

    modelo = incrustador or IncrustadorMiniLM()
    vectores = await asyncio.to_thread(modelo.incrustar, [pedido.consulta])
    if len(vectores) != 1:
        raise ValueError("El incrustador no devolvió el vector de la consulta.")
    documentos = await ChunkRepository.buscar_similares(
        vectores[0],
        pedido.limite,
        filtro_vectorial(pedido.filtros),
    )
    return RespuestaBusqueda(resultados=_ordenar([_desde_chunk(documento) for documento in documentos]))
