"""HU-DAT-003: deja las copias de nombres iguales al original.

Uso, desde backend/ y con el mismo .env del backend:
    python -m app.sincronizar_copias

Qué sincroniza (el nombre se copia para no hacer una consulta extra al leer):
- nombre del destino en guias.destino_nombre, chunks.metadatos.destino_nombre y paquetes.destinos[].nombre
- nombre del hotel en paquetes.hoteles[].nombre
No toca reservas.paquete_nombre ni precio_pactado: son lo pactado al reservar y deben conservarse.

Cada actualización es un updateMany que solo encuentra copias distintas del original, así que
ejecutarlo de nuevo no cambia nada y reporta 0. Las operaciones de cada colección van en un solo
bulk_write (un viaje a la base) y usan los índices idx_guias_destino, idx_paquetes_destino e
idx_paquetes_hotel.
"""

import sys

from bson import ObjectId
from pymongo import MongoClient, UpdateMany
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import settings


def operaciones_destino(destino_id: ObjectId, nombre: str) -> dict[str, list[UpdateMany]]:
    """Lo que hay que actualizar cuando un destino se llama `nombre`."""
    return {
        "guias": [UpdateMany({"destino_id": destino_id, "destino_nombre": {"$ne": nombre}},
                             {"$set": {"destino_nombre": nombre}})],
        "chunks": [UpdateMany({"metadatos.destino_id": destino_id, "metadatos.destino_nombre": {"$ne": nombre}},
                              {"$set": {"metadatos.destino_nombre": nombre}})],
        # $elemMatch encuentra el elemento con el nombre viejo y $ lo actualiza (un paquete lista cada destino una vez).
        "paquetes": [UpdateMany({"destinos": {"$elemMatch": {"destino_id": destino_id, "nombre": {"$ne": nombre}}}},
                                {"$set": {"destinos.$.nombre": nombre}})],
    }


def operaciones_hotel(hotel_id: ObjectId, nombre: str) -> dict[str, list[UpdateMany]]:
    return {
        "paquetes": [UpdateMany({"hoteles": {"$elemMatch": {"hotel_id": hotel_id, "nombre": {"$ne": nombre}}}},
                                {"$set": {"hoteles.$.nombre": nombre}})],
    }


def _aplicar(db: Database, operaciones: dict[str, list[UpdateMany]]) -> dict[str, int]:
    actualizados: dict[str, int] = {}
    for coleccion, lista in operaciones.items():
        actualizados[coleccion] = db[coleccion].bulk_write(lista, ordered=False).modified_count if lista else 0
    return actualizados


def sincronizar(db: Database) -> dict[str, int]:
    """Revisa todos los destinos y hoteles. Devuelve cuántos documentos actualizó en cada colección."""
    pendientes: dict[str, list[UpdateMany]] = {"guias": [], "chunks": [], "paquetes": []}
    for destino in db["destinos"].find({}, {"nombre": 1}):
        for coleccion, lista in operaciones_destino(destino["_id"], destino["nombre"]).items():
            pendientes[coleccion].extend(lista)
    for hotel in db["hoteles"].find({}, {"nombre": 1}):
        for coleccion, lista in operaciones_hotel(hotel["_id"], hotel["nombre"]).items():
            pendientes[coleccion].extend(lista)
    return _aplicar(db, pendientes)


def main() -> int:
    if not settings.mongo_configurado:
        print("Completa MONGO_URI y MONGO_DB_NAME en backend/.env antes de sincronizar.")
        return 1
    cliente = MongoClient(settings.mongo_uri)
    try:
        actualizados = sincronizar(cliente[settings.mongo_db_name])
    except PyMongoError as error:
        print(f"No se pudo sincronizar: {error}")
        return 1
    finally:
        cliente.close()
    print(f"Copias sincronizadas en {settings.mongo_db_name}:")
    for coleccion, cantidad in actualizados.items():
        print(f"  {coleccion:<9} {cantidad} documento(s) actualizado(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
