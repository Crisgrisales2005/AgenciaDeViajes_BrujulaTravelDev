from typing import Any

from bson import ObjectId
from pymongo import ReplaceOne

from app.config import settings
from app.repository.base import BaseRepository

NOMBRE_INDICE = "uq_chunk_doc_estrategia_indice"


def pipeline_vectorial(
    vector: list[float],
    limite: int,
    filtro: dict[str, Any] | None,
) -> list[dict[str, Any]]:
    """$vectorSearch primero y una proyección que no incluye el embedding."""
    busqueda: dict[str, Any] = {
        "index": settings.vector_index_chunks,
        "path": "embedding",
        "queryVector": vector,
        "numCandidates": max(limite * 10, limite),
        "limit": limite,
    }
    if filtro:
        busqueda["filter"] = filtro
    return [
        {"$vectorSearch": busqueda},
        {
            "$project": {
                "_id": 0,
                "puntaje": {"$meta": "vectorSearchScore"},
                "texto": "$chunk_texto",
                "metadatos": {
                    "idioma": "$metadatos.idioma",
                    "fecha": "$metadatos.fecha",
                    "etiquetas": "$metadatos.etiquetas",
                    "destino_id": "$metadatos.destino_id",
                    "destino_nombre": "$metadatos.destino_nombre",
                    "estrategia_chunking": "$estrategia_chunking",
                    "doc_id": "$doc_id",
                },
            }
        },
    ]


class ChunkRepository(BaseRepository):
    """Chunks de una guía. La clave única impide duplicar la misma ingesta."""

    collection_name = "chunks"

    @classmethod
    async def asegurar_indice(cls) -> None:
        await cls.collection().create_index(
            [("doc_id", 1), ("estrategia_chunking", 1), ("chunk_index", 1)],
            unique=True,
            name=NOMBRE_INDICE,
        )

    @classmethod
    async def reemplazar_estrategia(
        cls,
        doc_id: ObjectId,
        estrategia: str,
        documentos: list[dict[str, Any]],
    ) -> None:
        """Deja exactamente estos chunks para la guía y la estrategia."""
        if documentos:
            operaciones = [
                ReplaceOne(
                    {
                        "doc_id": doc_id,
                        "estrategia_chunking": estrategia,
                        "chunk_index": documento["chunk_index"],
                    },
                    documento,
                    upsert=True,
                )
                for documento in documentos
            ]
            await cls.collection().bulk_write(operaciones)

        await cls.collection().delete_many(
            {
                "doc_id": doc_id,
                "estrategia_chunking": estrategia,
                "chunk_index": {"$gte": len(documentos)},
            }
        )

    @classmethod
    async def buscar_similares(
        cls,
        vector: list[float],
        limite: int,
        filtro: dict[str, Any] | None,
    ) -> list[dict[str, Any]]:
        cursor = cls.collection().aggregate(pipeline_vectorial(vector, limite, filtro))
        return await cursor.to_list(length=limite)
