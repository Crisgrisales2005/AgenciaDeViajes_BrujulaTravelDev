"""HU-DAT-004: busca referencias a documentos que no existen (MongoDB no las verifica).

Uso, desde backend/ y con el mismo .env del backend:
    python -m app.auditar_referencias

Solo lee: cada revisión es una agregación ($lookup contra el _id de la colección referida, que
siempre tiene índice) y nunca modifica ni borra. Termina con código 1 si encuentra referencias
rotas, para poder usarlo en una revisión automática.
"""

import sys
from dataclasses import dataclass
from typing import Any

from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError

from app.config import settings

MAXIMO_IDS_EN_REPORTE = 20


@dataclass(frozen=True)
class Referencia:
    coleccion: str
    campo: str  # ruta del ObjectId, por ejemplo "solucion.agente_id" o "destinos.destino_id"
    referida: str
    arreglo: str | None = None  # si el campo está dentro de un arreglo, se desenrolla primero

    @property
    def nombre(self) -> str:
        return f"{self.coleccion}.{self.campo} → {self.referida}"


REFERENCIAS = [
    Referencia("guias", "destino_id", "destinos"),
    Referencia("hoteles", "destino_id", "destinos"),
    Referencia("reservas", "usuario_id", "usuarios"),
    Referencia("reservas", "agente_id", "agentes"),
    Referencia("reservas", "paquete_id", "paquetes"),
    Referencia("resenas", "usuario_id", "usuarios"),
    Referencia("resenas", "destino_id", "destinos"),
    Referencia("incidentes", "reserva_id", "reservas"),
    Referencia("incidentes", "usuario_id", "usuarios"),
    Referencia("incidentes", "solucion.agente_id", "agentes"),
    Referencia("chunks", "doc_id", "guias"),
    # Además de las que pide la HU: las referencias dentro de paquetes y de imágenes.
    Referencia("paquetes", "destinos.destino_id", "destinos", arreglo="destinos"),
    Referencia("paquetes", "hoteles.hotel_id", "hoteles", arreglo="hoteles"),
    Referencia("paquetes", "transportes.proveedor_id", "proveedores", arreglo="transportes"),
    Referencia("chunk_imagenes", "guia_id", "guias"),
    Referencia("chunk_imagenes", "destino_id", "destinos"),
]


def huerfanos(db: Database, referencia: Referencia) -> list[dict[str, Any]]:
    """Documentos de `coleccion` cuyo campo apunta a un _id que no existe en `referida`."""
    pipeline: list[dict[str, Any]] = []
    if referencia.arreglo:
        pipeline.append({"$unwind": f"${referencia.arreglo}"})
    pipeline += [
        {"$match": {referencia.campo: {"$exists": True}}},  # una solución opcional ausente no es un error
        {"$lookup": {"from": referencia.referida, "localField": referencia.campo, "foreignField": "_id",
                     "as": "_referido"}},
        {"$match": {"_referido": {"$size": 0}}},
        {"$project": {"_id": 1, "referencia": f"${referencia.campo}"}},
    ]
    return list(db[referencia.coleccion].aggregate(pipeline))


def auditar(db: Database) -> dict[str, list[dict[str, Any]]]:
    """Devuelve, por referencia, los documentos con la referencia rota (lista vacía si está bien)."""
    return {referencia.nombre: huerfanos(db, referencia) for referencia in REFERENCIAS}


def _imprimir(resultado: dict[str, list[dict[str, Any]]]) -> int:
    rotas = 0
    for nombre, documentos in resultado.items():
        if not documentos:
            print(f"  OK  {nombre}")
            continue
        rotas += len(documentos)
        ids = ", ".join(f"{d['_id']} (apunta a {d['referencia']})" for d in documentos[:MAXIMO_IDS_EN_REPORTE])
        resto = len(documentos) - MAXIMO_IDS_EN_REPORTE
        print(f"  ✗   {nombre}: {len(documentos)} rota(s): {ids}" + (f" y {resto} más" if resto > 0 else ""))
    return rotas


def main() -> int:
    if not settings.mongo_configurado:
        print("Completa MONGO_URI y MONGO_DB_NAME en backend/.env antes de auditar.")
        return 1
    cliente = MongoClient(settings.mongo_uri)
    try:
        resultado = auditar(cliente[settings.mongo_db_name])
    except PyMongoError as error:
        print(f"No se pudo auditar: {error}")
        return 1
    finally:
        cliente.close()
    print(f"Auditoría de referencias en {settings.mongo_db_name}:")
    rotas = _imprimir(resultado)
    print("\nSin referencias rotas." if rotas == 0 else f"\n{rotas} referencia(s) rota(s).")
    return 0 if rotas == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
