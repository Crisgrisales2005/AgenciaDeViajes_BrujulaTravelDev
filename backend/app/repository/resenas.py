from typing import Any

from bson import ObjectId

from app.repository.base import BaseRepository


class ResenaRepository(BaseRepository):
    """Reseñas: documento propio que referencia al usuario y al destino."""

    collection_name = "resenas"

    # De la más reciente a la más antigua; _id desempata para que las páginas sean estables.
    ORDEN = [("fecha", -1), ("_id", -1)]

    @classmethod
    async def de_destino(cls, destino_id: ObjectId, *, skip: int, limit: int) -> list[dict[str, Any]]:
        """Usa el índice idx_resenas_destino_fecha (destino_id, fecha -1): solo lee las de ese destino."""
        return await cls.find_all(filtro={"destino_id": destino_id}, skip=skip, limit=limit, orden=cls.ORDEN)

    @classmethod
    async def insertar(cls, documento: dict[str, Any], sesion: Any) -> ObjectId:
        resultado = await cls.collection().insert_one(documento, session=sesion)
        return resultado.inserted_id
