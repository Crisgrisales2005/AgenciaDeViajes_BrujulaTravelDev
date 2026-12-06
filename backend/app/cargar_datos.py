"""HU-DAT-001: carga los datos base de prueba.

Uso, desde backend/ y con el mismo .env del backend:
    python -m app.cargar_datos

Es repetible: cada documento se busca por una clave natural (nombre, código, documento) o
por un _id fijo derivado de su clave, y se actualiza en lugar de duplicarse. No borra nada.
Los validadores de cada colección (scripts/mongodb/crear_colecciones.js) rechazan cualquier
documento que no cumpla el modelo, así que una carga exitosa también los verifica.
"""

import hashlib
import sys
from typing import Any

from bson import ObjectId
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError, WriteError

from app import datos_semilla as datos
from app.config import settings


def oid_fijo(clave: str) -> ObjectId:
    """El mismo _id en cada ejecución para los documentos que no tienen clave natural."""
    return ObjectId(hashlib.sha1(f"brujula-travel:{clave}".encode()).hexdigest()[:24])


def _guardar(db: Database, coleccion: str, filtro: dict[str, Any], campos: dict[str, Any], clave: str) -> ObjectId:
    """Inserta o actualiza por la clave natural y devuelve el _id (el existente, si ya estaba)."""
    db[coleccion].update_one(
        filtro, {"$set": campos, "$setOnInsert": {"_id": oid_fijo(f"{coleccion}:{clave}")}}, upsert=True
    )
    return db[coleccion].find_one(filtro, {"_id": 1})["_id"]


def _reemplazar(db: Database, coleccion: str, clave: str, documento: dict[str, Any]) -> ObjectId:
    _id = oid_fijo(f"{coleccion}:{clave}")
    db[coleccion].replace_one({"_id": _id}, documento, upsert=True)
    return _id


def cargar(db: Database) -> dict[str, int]:
    destinos = {
        d["nombre"]: _guardar(db, "destinos", {"nombre": d["nombre"]}, d, d["nombre"]) for d in datos.DESTINOS
    }
    proveedores = {
        p["nombre"]: _guardar(db, "proveedores", {"nombre": p["nombre"]}, p, p["nombre"]) for p in datos.PROVEEDORES
    }
    hoteles = {}
    for h in datos.HOTELES:
        campos = {k: v for k, v in h.items() if k != "destino"} | {"destino_id": destinos[h["destino"]]}
        hoteles[h["nombre"]] = _guardar(db, "hoteles", {"nombre": h["nombre"]}, campos, h["nombre"])
    agentes = {
        a["codigo"]: _guardar(db, "agentes", {"codigo": a["codigo"]}, a, a["codigo"]) for a in datos.AGENTES
    }
    # $set no toca historial_consultas: el historial del usuario de demostración se conserva.
    usuarios = {
        u["documento"]: _guardar(db, "usuarios", {"documento": u["documento"]}, u, u["documento"])
        for u in datos.USUARIOS
    }

    paquetes: dict[str, dict[str, Any]] = {}
    for p in datos.PAQUETES:
        campos = {
            "nombre": p["nombre"],
            "descripcion": p["descripcion"],
            "duracion": p["duracion"],
            "precio": p["precio"],
            "cupos": p["capacidad"],  # se recalcula al final con las reservas
            "fecha_viaje": p["fecha_viaje"],
            # Copias controladas: el nombre se copia tal como está en el original al cargar.
            "destinos": [{"destino_id": destinos[n], "nombre": n} for n in p["destinos"]],
            "hoteles": [{"hotel_id": hoteles[n], "nombre": n} for n in p["hoteles"]],
            "itinerario": [{"dia": i, **dia} for i, dia in enumerate(p["itinerario"], start=1)],
            "transportes": [
                {
                    "tipo": t["tipo"],
                    "lugar_origen": t["lugar_origen"],
                    "lugar_destino": t["lugar_destino"],
                    "proveedor_id": proveedores[t["proveedor"]],
                }
                for t in p["transportes"]
            ],
        }
        _id = _guardar(db, "paquetes", {"nombre": p["nombre"]}, campos, p["clave"])
        paquetes[p["clave"]] = {"_id": _id, "nombre": p["nombre"], "precio": p["precio"],
                                "fecha_viaje": p["fecha_viaje"], "capacidad": p["capacidad"]}

    reservas: dict[str, dict[str, Any]] = {}
    for r in datos.RESERVAS:
        paquete = paquetes[r["paquete"]]
        documento = {
            "usuario_id": usuarios[r["usuario"]],
            "agente_id": agentes[r["agente"]],
            "paquete_id": paquete["_id"],
            "paquete_nombre": paquete["nombre"],
            "precio_pactado": paquete["precio"],
            "total": paquete["precio"] * len(r["pasajeros"]),
            "fecha_reserva": r["fecha_reserva"],
            "fecha_viaje": r.get("fecha_viaje", paquete["fecha_viaje"]),
            "estado": r["estado"],
            "pasajeros": r["pasajeros"],
            "pagos": r["pagos"],
        }
        reservas[r["clave"]] = {"_id": _reemplazar(db, "reservas", r["clave"], documento),
                                "usuario_id": documento["usuario_id"]}

    for numero, resena in enumerate(datos.RESENAS, start=1):
        _reemplazar(db, "resenas", f"resena-{numero}", {
            "usuario_id": usuarios[resena["usuario"]],
            "destino_id": destinos[resena["destino"]],
            "fecha": resena["fecha"],
            "calificacion": resena["calificacion"],
            "comentario": resena["comentario"],
        })

    for numero, incidente in enumerate(datos.INCIDENTES, start=1):
        reserva = reservas[incidente["reserva"]]
        documento = {
            "reserva_id": reserva["_id"],
            "usuario_id": reserva["usuario_id"],
            "tipo": incidente["tipo"],
            "descripcion": incidente["descripcion"],
            "fecha_reporte": incidente["fecha_reporte"],
            "prioridad": incidente["prioridad"],
            "estado": "resuelto" if incidente["solucion"] else "abierto",
        }
        if incidente["solucion"]:
            solucion = incidente["solucion"]
            documento["solucion"] = {
                "agente_id": agentes[solucion["agente"]],
                "descripcion": solucion["descripcion"],
                "fecha": solucion["fecha"],
            }
        _reemplazar(db, "incidentes", f"incidente-{numero}", documento)

    _recalcular_cupos(db, paquetes.values())
    _recalcular_calificaciones(db)

    return {
        "destinos": len(destinos), "proveedores": len(proveedores), "hoteles": len(hoteles),
        "agentes": len(agentes), "usuarios": len(usuarios), "paquetes": len(paquetes),
        "reservas": len(reservas), "resenas": len(datos.RESENAS), "incidentes": len(datos.INCIDENTES),
    }


def _recalcular_cupos(db: Database, paquetes) -> None:
    """cupos = capacidad - pasajeros de las reservas no canceladas (incluye las creadas por la API)."""
    for paquete in paquetes:
        ocupados = next(db["reservas"].aggregate([
            {"$match": {"paquete_id": paquete["_id"], "estado": {"$ne": "cancelada"}}},
            {"$group": {"_id": None, "pasajeros": {"$sum": {"$size": "$pasajeros"}}}},
        ]), {"pasajeros": 0})["pasajeros"]
        cupos = max(paquete["capacidad"] - ocupados, 0)
        db["paquetes"].update_one({"_id": paquete["_id"]}, {"$set": {"cupos": cupos}})


def _recalcular_calificaciones(db: Database) -> None:
    """Deja calificacion_promedio y total_resenas iguales a lo que dicen todas las reseñas guardadas."""
    resumen = {
        fila["_id"]: fila
        for fila in db["resenas"].aggregate([
            {"$group": {"_id": "$destino_id", "promedio": {"$avg": "$calificacion"}, "total": {"$sum": 1}}}
        ])
    }
    for destino in db["destinos"].find({}, {"_id": 1}):
        fila = resumen.get(destino["_id"])
        if fila:
            cambios = {"$set": {"calificacion_promedio": fila["promedio"], "total_resenas": fila["total"]}}
        else:
            cambios = {"$unset": {"calificacion_promedio": "", "total_resenas": ""}}
        db["destinos"].update_one({"_id": destino["_id"]}, cambios)


def main() -> int:
    if not settings.mongo_configurado:
        print("Completa MONGO_URI y MONGO_DB_NAME en backend/.env antes de cargar datos.")
        return 1
    cliente: MongoClient = MongoClient(settings.mongo_uri)
    try:
        db = cliente[settings.mongo_db_name]
        resumen = cargar(db)
    except WriteError as error:
        print("Un documento no cumple el validador de su colección:")
        print(error.details)
        return 1
    except PyMongoError as error:
        print(f"No se pudo cargar en MongoDB: {error}")
        return 1
    finally:
        cliente.close()

    print(f"Datos base cargados en {settings.mongo_db_name} (sin duplicar):")
    for coleccion, cantidad in resumen.items():
        print(f"  {coleccion:12} {cantidad}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
