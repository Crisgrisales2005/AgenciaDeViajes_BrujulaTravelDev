from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument

from app.repository.base import BaseRepository


class PaqueteRepository(BaseRepository):
    """Paquetes. Itinerario, transportes y copias de destinos y hoteles viven en el mismo documento."""

    collection_name = "paquetes"

    @classmethod
    async def descontar_cupos(cls, paquete_id: ObjectId, cantidad: int, sesion: Any) -> dict[str, Any] | None:
        """Resta cupos solo si alcanzan: el filtro y el $inc son una sola operación atómica.

        Dos reservas simultáneas por los últimos cupos no pueden dejar cupos negativos: la
        segunda ya no cumple cupos >= cantidad. Devuelve None si no alcanzan o no existe.
        """
        return await cls.collection().find_one_and_update(
            {"_id": paquete_id, "cupos": {"$gte": cantidad}},
            {"$inc": {"cupos": -cantidad}},
            projection={"nombre": 1, "precio": 1, "cupos": 1},
            return_document=ReturnDocument.AFTER,
            session=sesion,
        )

    @classmethod
    async def devolver_cupos(cls, paquete_id: ObjectId, cantidad: int, sesion: Any) -> None:
        await cls.collection().update_one({"_id": paquete_id}, {"$inc": {"cupos": cantidad}}, session=sesion)

    @classmethod
    async def cupos(cls, paquete_id: ObjectId, sesion: Any) -> int | None:
        documento = await cls.collection().find_one({"_id": paquete_id}, {"cupos": 1}, session=sesion)
        return None if documento is None else int(documento.get("cupos", 0))
