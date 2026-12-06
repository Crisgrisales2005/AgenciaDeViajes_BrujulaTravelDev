from typing import Any

from bson import ObjectId

from app.repository.base import BaseRepository


class IncidenteRepository(BaseRepository):
    """Incidentes. La solución va embebida y solo existe si el incidente está resuelto."""

    collection_name = "incidentes"

    # _id desempata para que las páginas sean estables.
    ORDEN_REPORTE = [("fecha_reporte", -1), ("_id", -1)]
    ORDEN_SOLUCION = [("solucion.fecha", -1), ("_id", -1)]

    @classmethod
    async def de_usuario(cls, usuario_id: ObjectId, *, skip: int, limit: int) -> list[dict[str, Any]]:
        """Usa el índice idx_incidentes_usuario_fecha (usuario_id, fecha_reporte -1)."""
        return await cls.find_all(
            filtro={"usuario_id": usuario_id},
            skip=skip,
            limit=limit,
            orden=cls.ORDEN_REPORTE,
            excluir=["usuario_id"],
        )

    @classmethod
    async def resueltos_por(cls, agente_id: ObjectId, *, skip: int, limit: int) -> list[dict[str, Any]]:
        """Usa el índice parcial idx_incidentes_soluciones_agente.

        El filtro repite estado: "resuelto", la condición del índice parcial; sin ella Mongo no lo usa.
        """
        return await cls.find_all(
            filtro={"estado": "resuelto", "solucion.agente_id": agente_id},
            skip=skip,
            limit=limit,
            orden=cls.ORDEN_SOLUCION,
            excluir=["usuario_id", "descripcion"],
        )
