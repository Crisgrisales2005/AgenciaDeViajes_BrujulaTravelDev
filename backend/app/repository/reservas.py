from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument

from app.repository.base import BaseRepository, documento_publico


class ReservaRepository(BaseRepository):
    """Reservas. Pasajeros y pagos van embebidos; usuario, agente y paquete se referencian."""

    collection_name = "reservas"

    # De la más reciente a la más antigua; _id desempata para que las páginas sean estables.
    ORDEN = [("fecha_reserva", -1), ("_id", -1)]

    @classmethod
    async def listar(cls, *, skip: int, limit: int) -> list[dict[str, Any]]:
        """Usa el índice idx_reservas_fecha."""
        return await cls.find_all(skip=skip, limit=limit, orden=cls.ORDEN)

    @classmethod
    async def de_usuario(cls, usuario_id: ObjectId, *, skip: int, limit: int) -> list[dict[str, Any]]:
        """Usa el índice idx_reservas_usuario_fecha (usuario_id, fecha_reserva -1)."""
        return await cls.find_all(filtro={"usuario_id": usuario_id}, skip=skip, limit=limit, orden=cls.ORDEN)

    @classmethod
    async def insertar(cls, documento: dict[str, Any], sesion: Any) -> ObjectId:
        resultado = await cls.collection().insert_one(documento, session=sesion)
        return resultado.inserted_id

    @classmethod
    async def estado(cls, reserva_id: ObjectId, sesion: Any = None) -> str | None:
        documento = await cls.collection().find_one({"_id": reserva_id}, {"estado": 1}, session=sesion)
        return None if documento is None else documento.get("estado")

    @classmethod
    async def cancelar(cls, reserva_id: ObjectId, sesion: Any) -> dict[str, Any] | None:
        """Pasa a cancelada solo si no lo está ni está completada, en una sola operación.

        Si dos cancelaciones llegan a la vez, solo una encuentra la reserva sin cancelar, así que
        los cupos se devuelven una sola vez. Pasajeros y pagos se conservan.
        """
        return await cls.collection().find_one_and_update(
            {"_id": reserva_id, "estado": {"$nin": ["cancelada", "completada"]}},
            {"$set": {"estado": "cancelada"}},
            projection={"paquete_id": 1, "pasajeros": 1},
            return_document=ReturnDocument.BEFORE,
            session=sesion,
        )

    @classmethod
    async def agregar_pago(cls, reserva_id: ObjectId, pago: dict[str, Any]) -> dict[str, Any] | None:
        """Agrega el pago solo si la reserva no está cancelada y la suma no supera el total.

        La verificación ($expr sobre los pagos ya guardados) y el $push son una sola operación
        atómica sobre el documento: dos pagos simultáneos no pueden superar el total.
        """
        documento = await cls.collection().find_one_and_update(
            {
                "_id": reserva_id,
                "estado": {"$ne": "cancelada"},
                "$expr": {"$lte": [{"$add": [{"$sum": "$pagos.monto"}, pago["monto"]]}, "$total"]},
            },
            {"$push": {"pagos": pago}},
            return_document=ReturnDocument.AFTER,
        )
        return None if documento is None else documento_publico(documento)
