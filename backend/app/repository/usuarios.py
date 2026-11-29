from datetime import datetime
from typing import Any

from bson import ObjectId

from app.repository.base import BaseRepository
from app.services.errors import RecursoNoEncontrado


class UsuarioRepository(BaseRepository):
    """Usuarios. El historial vive embebido y no pasa de 50 consultas."""

    collection_name = "usuarios"

    @classmethod
    async def agregar_historial(
        cls,
        usuario_id: ObjectId,
        consulta: str,
        respuesta: str,
        fecha: datetime,
    ) -> None:
        resultado = await cls.collection().update_one(
            {"_id": usuario_id},
            {
                "$push": {
                    "historial_consultas": {
                        "$each": [{"consulta": consulta, "respuesta": respuesta, "fecha": fecha}],
                        "$slice": -50,
                    }
                }
            },
        )
        if resultado.matched_count == 0:
            raise RecursoNoEncontrado("No hay un usuario con ese identificador.")

    @classmethod
    async def historial(cls, usuario_id: str) -> list[dict[str, Any]]:
        """Lee solo el arreglo de ese usuario. Lo más nuevo queda primero."""
        object_id = cls._id_valido(usuario_id)
        documento = await cls.collection().find_one({"_id": object_id}, {"historial_consultas": 1})
        if documento is None:
            raise RecursoNoEncontrado("No hay un usuario con ese identificador.")
        entradas = documento.get("historial_consultas") or []
        if not isinstance(entradas, list):
            return []
        return list(reversed(entradas))
