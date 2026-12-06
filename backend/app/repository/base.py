from collections.abc import Awaitable, Callable
from datetime import date, datetime
from typing import Any, TypeVar

from bson import ObjectId
from bson.errors import InvalidId

from app.database import get_database
from app.services.errors import IdentificadorInvalido

T = TypeVar("T")


def _valor_publico(value: Any) -> Any:
    """ObjectId a texto y fechas a YYYY-MM-DD, también dentro de subdocumentos y arreglos."""
    if isinstance(value, ObjectId):
        return str(value)
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, dict):
        return {key: _valor_publico(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_valor_publico(item) for item in value]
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

    @staticmethod
    async def en_transaccion(operacion: Callable[[Any], Awaitable[T]]) -> T:
        """Ejecuta operacion(sesion) en una transacción: o se aplica todo o nada.

        with_transaction reintenta solo si Mongo reporta un conflicto transitorio (dos
        transacciones sobre el mismo documento); una excepción de dominio la aborta.
        """
        cliente = get_database().client
        async with await cliente.start_session() as sesion:
            return await sesion.with_transaction(operacion)

    @classmethod
    async def find_all(
        cls,
        *,
        filtro: dict[str, Any] | None = None,
        skip: int = 0,
        limit: int = 100,
        excluir: list[str] | None = None,
        orden: list[tuple[str, int]] | None = None,
    ) -> list[dict[str, Any]]:
        proyeccion = {campo: 0 for campo in excluir} if excluir else None
        cursor = cls.collection().find(filtro or {}, proyeccion)
        if orden:
            # Sin un orden fijo, skip y limit pueden repetir o saltar documentos entre páginas.
            cursor = cursor.sort(orden)
        cursor = cursor.skip(skip).limit(limit)
        documents = await cursor.to_list(length=limit)
        return [documento_publico(document) for document in documents]

    @classmethod
    async def find_by_id(cls, document_id: str) -> dict[str, Any] | None:
        object_id = cls._id_valido(document_id)
        document = await cls.collection().find_one({"_id": object_id})
        if document is None:
            return None
        return documento_publico(document)

    @classmethod
    async def existe(cls, object_id: ObjectId, sesion: Any = None) -> bool:
        """Solo lee el _id: sirve para verificar referencias antes de insertar."""
        documento = await cls.collection().find_one({"_id": object_id}, {"_id": 1}, session=sesion)
        return documento is not None
