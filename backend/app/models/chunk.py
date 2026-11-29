from datetime import datetime
from typing import Any

from bson import ObjectId

from app.config import settings

MAX_TOKENS_CHUNK = settings.max_tokens_chunk


def construir_chunk(
    *,
    doc_id: ObjectId,
    chunk_index: int,
    estrategia: str,
    chunk_texto: str,
    embedding: list[float],
    n_tokens: int,
    metadatos: dict[str, Any],
    fecha_ingesta: datetime,
) -> dict[str, Any]:
    """Arma el documento que exige el validador de la colección chunks."""
    if estrategia not in ("fixed-size", "sentence-aware"):
        raise ValueError(f"Estrategia de chunking desconocida: {estrategia}")
    if chunk_index < 0:
        raise ValueError("chunk_index no puede ser negativo.")
    if not chunk_texto.strip():
        raise ValueError("El texto del chunk no puede estar vacío.")
    if not 1 <= n_tokens <= MAX_TOKENS_CHUNK:
        raise ValueError(f"n_tokens tiene que estar entre 1 y {MAX_TOKENS_CHUNK}.")
    dimensiones = settings.embedding_dimensions
    if len(embedding) != dimensiones:
        raise ValueError(f"El embedding tiene que tener {dimensiones} dimensiones.")

    metadatos_chunk: dict[str, Any] = {
        "idioma": metadatos["idioma"],
        "fecha": metadatos["fecha"],
        "destino_id": metadatos["destino_id"],
        "destino_nombre": metadatos["destino_nombre"],
    }
    if "etiquetas" in metadatos:
        metadatos_chunk["etiquetas"] = list(metadatos["etiquetas"])

    return {
        "doc_id": doc_id,
        "chunk_index": chunk_index,
        "estrategia_chunking": estrategia,
        "chunk_texto": chunk_texto,
        "embedding": list(embedding),
        "modelo": settings.embedding_model,
        "fecha_ingesta": fecha_ingesta,
        "n_tokens": n_tokens,
        "metadatos": metadatos_chunk,
    }
