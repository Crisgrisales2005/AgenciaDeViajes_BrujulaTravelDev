from typing import Any

from bson import ObjectId

from app.config import settings
from app.repository.base import BaseRepository


def pipeline_imagenes(vector: list[float], limite: int) -> list[dict[str, Any]]:
    """$vectorSearch primero y una proyección que no incluye el embedding."""
    return [
        {
            "$vectorSearch": {
                "index": settings.vector_index_imagenes,
                "path": "embedding",
                "queryVector": vector,
                "numCandidates": max(limite * 10, limite),
                "limit": limite,
            }
        },
        {
            "$project": {
                "puntaje": {"$meta": "vectorSearchScore"},
                "url": 1,
                "pie": 1,
                "guia_id": 1,
            }
        },
    ]


class ImagenRepository(BaseRepository):
    """Imágenes de las guías. El archivo no se guarda: solo la URL y el vector."""

    collection_name = "chunk_imagenes"

    @classmethod
    async def pendientes(cls) -> list[dict[str, Any]]:
        cursor = cls.collection().find({"estado": "pendiente"})
        return await cursor.to_list(length=None)

    @classmethod
    async def marcar_procesada(
        cls,
        imagen_id: ObjectId,
        embedding: list[float],
        modelo: str,
    ) -> None:
        await cls.collection().update_one(
            {"_id": imagen_id},
            {
                "$set": {
                    "estado": "procesada",
                    "embedding": list(embedding),
                    "modelo": modelo,
                },
                "$unset": {"error_msg": ""},
            },
        )

    @classmethod
    async def marcar_error(cls, imagen_id: ObjectId, mensaje: str) -> None:
        await cls.collection().update_one(
            {"_id": imagen_id},
            {
                "$set": {"estado": "error", "error_msg": mensaje},
                "$unset": {"embedding": "", "modelo": ""},
            },
        )

    @classmethod
    async def buscar_similares(cls, vector: list[float], limite: int) -> list[dict[str, Any]]:
        cursor = cls.collection().aggregate(pipeline_imagenes(vector, limite))
        return await cursor.to_list(length=limite)
