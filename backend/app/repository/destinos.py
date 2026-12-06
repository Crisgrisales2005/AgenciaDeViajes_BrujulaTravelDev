from typing import Any

from bson import ObjectId

from app.repository.base import BaseRepository

# Valores actuales del destino; un destino sin reseñas no tiene los campos (cuentan como 0).
_TOTAL = {"$ifNull": ["$total_resenas", 0]}
_PROMEDIO = {"$ifNull": ["$calificacion_promedio", 0]}


class DestinoRepository(BaseRepository):
    """Destinos de la agencia."""

    collection_name = "destinos"

    # Por nombre y, si dos coinciden, por _id: así cada página es estable.
    ORDEN = [("nombre", 1), ("_id", 1)]

    # Ranking: mejor promedio primero, desempata el que tiene más reseñas y luego el nombre.
    ORDEN_RANKING = [("calificacion_promedio", -1), ("total_resenas", -1), ("nombre", 1)]

    @classmethod
    async def listar(cls, *, skip: int, limit: int) -> list[dict[str, Any]]:
        return await cls.find_all(skip=skip, limit=limit, orden=cls.ORDEN)

    @classmethod
    async def sumar_calificacion(cls, destino_id: ObjectId, calificacion: int, sesion: Any) -> bool:
        """Suma una reseña al promedio sin releer las reseñas: (promedio * total + nueva) / (total + 1).

        Es una actualización con pipeline: Mongo calcula con los valores guardados en el mismo
        documento, así que dos reseñas simultáneas no se pisan. Devuelve False si el destino no existe.
        """
        resultado = await cls.collection().update_one(
            {"_id": destino_id},
            [
                {
                    "$set": {
                        "calificacion_promedio": {
                            "$divide": [
                                {"$add": [{"$multiply": [_PROMEDIO, _TOTAL]}, calificacion]},
                                {"$add": [_TOTAL, 1]},
                            ]
                        },
                        "total_resenas": {"$add": [_TOTAL, 1]},
                    }
                }
            ],
            session=sesion,
        )
        return resultado.matched_count == 1

    @classmethod
    async def mejor_calificados(cls, limit: int) -> list[dict[str, Any]]:
        """Lee los campos calculados del destino, sin recorrer las reseñas.

        El filtro total_resenas >= 1 coincide con el índice parcial idx_destinos_ranking.
        """
        return await cls.find_all(
            filtro={"total_resenas": {"$gte": 1}},
            limit=limit,
            orden=cls.ORDEN_RANKING,
            excluir=["descripcion", "ubicacion"],
        )
