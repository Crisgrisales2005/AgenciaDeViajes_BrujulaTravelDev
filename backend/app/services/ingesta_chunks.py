from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId

from app.models.chunk import construir_chunk
from app.repository.chunks import ChunkRepository
from app.services.chunking import ESTRATEGIAS, fragmentar
from app.services.embeddings import Incrustador
from app.services.errors import IdentificadorInvalido


def _doc_id(guia: dict[str, Any]) -> ObjectId:
    valor = guia.get("_id", guia.get("id"))
    if isinstance(valor, ObjectId):
        return valor
    try:
        return ObjectId(str(valor))
    except (InvalidId, TypeError) as error:
        raise IdentificadorInvalido("El identificador de la guía no es un ObjectId válido.") from error


def _metadatos(guia: dict[str, Any]) -> dict[str, Any]:
    metadatos: dict[str, Any] = {
        "idioma": guia["idioma"],
        "fecha": guia["fecha"],
        "destino_id": guia["destino_id"],
        "destino_nombre": guia["destino_nombre"],
    }
    if "etiquetas" in guia:
        metadatos["etiquetas"] = list(guia["etiquetas"])
    return metadatos


async def ingerir_guia(
    guia: dict[str, Any],
    incrustador: Incrustador,
    repositorio: type[ChunkRepository] = ChunkRepository,
) -> int:
    """Fragmenta la guía con las dos estrategias y reemplaza sus chunks."""
    await repositorio.asegurar_indice()
    doc_id = _doc_id(guia)
    contenido = str(guia.get("contenido") or "")
    metadatos = _metadatos(guia)
    por_estrategia = {
        estrategia: fragmentar(contenido, estrategia, incrustador) for estrategia in ESTRATEGIAS
    }
    fecha_ingesta = datetime.now(timezone.utc)
    total = 0

    for estrategia, fragmentos in por_estrategia.items():
        vectores = incrustador.incrustar([fragmento.texto for fragmento in fragmentos])
        if len(vectores) != len(fragmentos):
            raise ValueError("El incrustador devolvió una cantidad distinta de vectores.")
        documentos = [
            construir_chunk(
                doc_id=doc_id,
                chunk_index=indice,
                estrategia=estrategia,
                chunk_texto=fragmento.texto,
                embedding=vector,
                n_tokens=fragmento.n_tokens,
                metadatos=metadatos,
                fecha_ingesta=fecha_ingesta,
            )
            for indice, (fragmento, vector) in enumerate(zip(fragmentos, vectores, strict=True))
        ]
        await repositorio.reemplazar_estrategia(doc_id, estrategia, documentos)
        total += len(documentos)
    return total
