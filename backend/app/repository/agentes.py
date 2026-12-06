from datetime import datetime
from typing import Any

from bson import ObjectId

from app.repository.base import BaseRepository, documento_publico


class AgenteRepository(BaseRepository):
    """Agentes de la agencia."""

    collection_name = "agentes"

    @classmethod
    async def nombre(cls, agente_id: ObjectId) -> str | None:
        """Lee solo el nombre. None si el agente no existe."""
        documento = await cls.collection().find_one({"_id": agente_id}, {"nombre": 1})
        return None if documento is None else documento.get("nombre")

    @classmethod
    async def ventas(
        cls,
        estados_venta: list[str],
        desde: datetime | None = None,
        hasta: datetime | None = None,
    ) -> list[dict[str, Any]]:
        """Número de reservas y total vendido por agente, calculado en Mongo con una agregación.

        Parte de agentes para que un agente sin ventas aparezca con 0. El $unwind va justo después
        del $lookup: Mongo los une en una sola etapa y recorre las reservas una a una, sin armar un
        arreglo con todas las reservas de cada agente (el $lookup usa idx_reservas_agente_fecha).
        hasta es exclusivo.
        """
        condiciones: list[dict[str, Any]] = [{"$in": ["$reserva.estado", estados_venta]}]
        if desde is not None:
            condiciones.append({"$gte": ["$reserva.fecha_reserva", desde]})
        if hasta is not None:
            condiciones.append({"$lt": ["$reserva.fecha_reserva", hasta]})
        es_venta = {"$and": condiciones}

        pipeline = [
            {"$lookup": {"from": "reservas", "localField": "_id", "foreignField": "agente_id", "as": "reserva"}},
            {"$unwind": {"path": "$reserva", "preserveNullAndEmptyArrays": True}},
            {
                "$group": {
                    "_id": "$_id",
                    "codigo": {"$first": "$codigo"},
                    "nombre": {"$first": "$nombre"},
                    "numero_reservas": {"$sum": {"$cond": [es_venta, 1, 0]}},
                    "total_vendido": {"$sum": {"$cond": [es_venta, "$reserva.total", 0]}},
                }
            },
            {"$sort": {"total_vendido": -1, "numero_reservas": -1, "codigo": 1}},
        ]
        filas = await cls.collection().aggregate(pipeline).to_list(length=None)
        return [documento_publico(fila) for fila in filas]
