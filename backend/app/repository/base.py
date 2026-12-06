from datetime import date, datetime
from typing import Any

from bson import ObjectId
from bson.errors import InvalidId

from app.database import get_database
from app.services.errors import IdentificadorInvalido


def _valor_publico(value: Any) -> Any:
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return value


def documento_publico(document: dict[str, Any]) -> dict[str, Any]:
    """Convierte un documento de Mongo al JSON que espera el front."""
    publico: dict[str, Any] = {}
    for key, value in document.items():
        if key == "_id":
            publico["id"] = str(value)
            continue
        publico[key] = _valor_publico(value)
    return publico


class BaseRepository:
    """Operaciones comunes contra una colección de MongoDB."""

    collection_name: str

    @classmethod
    def collection(cls):
        return get_database()[cls.collection_name]

    @staticmethod
    def _id_valido(document_id: str) -> ObjectId:
        try:
            return ObjectId(document_id)
        except (InvalidId, TypeError) as error:
            raise IdentificadorInvalido("El identificador no es un ObjectId válido.") from error

    @classmethod
    async def find_all(
        cls,
        *,
        skip: int = 0,
        limit: int = 100,
        excluir: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        proyeccion = {campo: 0 for campo in excluir} if excluir else None
        cursor = cls.collection().find({}, proyeccion).skip(skip).limit(limit)
        documents = await cursor.to_list(length=limit)
        return [documento_publico(document) for document in documents]

    @classmethod
    async def find_by_id(cls, document_id: str) -> dict[str, Any] | None:
        object_id = cls._id_valido(document_id)
        document = await cls.collection().find_one({"_id": object_id})
        if document is None:
            return None
        return documento_publico(document)
