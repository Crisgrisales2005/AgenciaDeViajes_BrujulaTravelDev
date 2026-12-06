"""Base en memoria (mongomock-motor) para las pruebas: ninguna abre Atlas ni necesita .env."""

import asyncio
from typing import Any

import pytest
from bson import ObjectId
from fastapi.testclient import TestClient
from mongomock_motor import AsyncMongoMockClient

from app.repository.base import BaseRepository


async def _sin_transaccion(operacion):
    # mongomock no soporta sesiones: la operación corre igual, con sesion=None.
    # La atomicidad real de la transacción se comprueba contra Atlas, no aquí.
    return await operacion(None)


@pytest.fixture
def db(monkeypatch: pytest.MonkeyPatch):
    base = AsyncMongoMockClient()["brujula_pruebas"]
    monkeypatch.setattr("app.repository.base.get_database", lambda: base)
    monkeypatch.setattr(BaseRepository, "en_transaccion", staticmethod(_sin_transaccion))
    return base


@pytest.fixture
def client() -> TestClient:
    from app.main import app

    # Sin "with": no corre el lifespan, así que nunca intenta conectarse a Atlas.
    return TestClient(app)


def correr(corrutina):
    """Ejecuta una operación async de la base falsa desde una prueba síncrona."""
    return asyncio.run(corrutina)


def insertar(db, coleccion: str, **campos: Any) -> dict[str, Any]:
    documento = {"_id": ObjectId(), **campos}
    db.delegate[coleccion].insert_one(documento)  # delegate: la misma base, en modo síncrono
    return documento


def leer(db, coleccion: str, _id: ObjectId) -> dict[str, Any] | None:
    return db.delegate[coleccion].find_one({"_id": _id})


class _ColeccionEspia:
    def __init__(self, coleccion, nombre: str, registro: list[tuple[str, str]]):
        self._coleccion = coleccion
        self._nombre = nombre
        self._registro = registro

    def __getattr__(self, metodo: str):
        atributo = getattr(self._coleccion, metodo)
        if callable(atributo):
            self._registro.append((self._nombre, metodo))
        return atributo


class EspiaDeBase:
    """Envuelve la base en memoria y anota (colección, operación) de cada acceso."""

    def __init__(self, base):
        self._base = base
        self.operaciones: list[tuple[str, str]] = []

    def __getitem__(self, nombre: str):
        return _ColeccionEspia(self._base[nombre], nombre, self.operaciones)


@pytest.fixture
def espia(db, monkeypatch: pytest.MonkeyPatch) -> EspiaDeBase:
    """Para comprobar cuántas consultas hace un endpoint y a qué colecciones."""
    envoltura = EspiaDeBase(db)
    monkeypatch.setattr("app.repository.base.get_database", lambda: envoltura)
    return envoltura


@pytest.fixture
def semilla(db):
    """Carga los datos base de HU-DAT-001 en la base en memoria y devuelve la base síncrona."""
    from app.cargar_datos import cargar

    cargar(db.delegate)
    return db.delegate
