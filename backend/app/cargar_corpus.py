"""HU-DAT-002: carga en MongoDB el corpus de app/corpus (guías de Wikivoyage e imágenes de Commons).

Uso, desde backend/ y con el mismo .env del backend (los destinos deben existir: python -m app.cargar_datos):
    python -m app.cargar_corpus
Después, para que el RAG y la búsqueda usen el corpus:
    python -m app.ingesta_chunks      # fragmenta y vectoriza todas las guías
    python -m app.ingesta_imagenes    # vectoriza las imágenes pendientes (los archivos no se guardan en Mongo)

Es repetible: cada guía y cada imagen tiene un _id fijo derivado de su clave, así que volver a cargar
actualiza en lugar de duplicar. No toca las guías que no vienen del corpus.

Cada imagen se asocia a las guías "See"/"Ver" de su destino en los dos idiomas (o a la primera guía del
destino en ese idioma si no hay esa sección), y cada guía guarda copiados la miniatura, el pie, el autor
y la licencia. En chunk_imagenes la imagen queda "pendiente" hasta que ingesta_imagenes calcula su vector.
"""

import json
import sys
from datetime import UTC, datetime
from typing import Any

from bson import ObjectId
from pymongo import MongoClient
from pymongo.database import Database
from pymongo.errors import PyMongoError, WriteError

from app.cargar_datos import oid_fijo
from app.config import settings
from app.descargar_corpus import ARCHIVO_GUIAS, ARCHIVO_IMAGENES, INTRODUCCION, SECCION_CON_FOTOS

MAXIMO_IMAGENES_POR_GUIA = 50  # el mismo tope del validador de guias


def leer_corpus() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    guias = json.loads(ARCHIVO_GUIAS.read_text(encoding="utf-8"))
    imagenes = json.loads(ARCHIVO_IMAGENES.read_text(encoding="utf-8"))
    return guias, imagenes


def _guias_con_fotos(guias: list[dict[str, Any]], destino: str) -> list[dict[str, Any]]:
    """Las guías See/Ver del destino; en un idioma sin esa sección, su introducción o su primera guía."""
    elegidas = []
    for idioma in sorted({g["idioma"] for g in guias if g["destino"] == destino}):
        propias = [g for g in guias if g["destino"] == destino and g["idioma"] == idioma]
        seccion = [g for g in propias if g["clave"].endswith(f":{SECCION_CON_FOTOS[idioma]}")]
        intro = [g for g in propias if g["clave"].endswith(f":{INTRODUCCION[idioma]}")]
        elegidas.extend(seccion or intro[:1] or propias[:1])
    return elegidas


def cargar_corpus(db: Database, guias: list[dict[str, Any]], imagenes: list[dict[str, Any]]) -> dict[str, int]:
    destinos = {d["nombre"]: d["_id"] for d in db["destinos"].find({}, {"nombre": 1})}
    faltan = sorted({g["destino"] for g in guias} - destinos.keys())
    if faltan:
        raise ValueError(f"Faltan destinos en la base (ejecuta python -m app.cargar_datos): {', '.join(faltan)}")

    id_guia = {g["clave"]: oid_fijo(f"guias:{g['clave']}") for g in guias}
    copias: dict[str, list[dict[str, Any]]] = {g["clave"]: [] for g in guias}
    anteriores = {
        imagen["_id"]: imagen.get("url")
        for imagen in db["chunk_imagenes"].find({"_id": {"$in": [oid_fijo(f"chunk_imagenes:{i['archivo']}") for i in imagenes]}},
                                               {"url": 1})
    }
    ahora = datetime.now(UTC).replace(tzinfo=None)
    nuevas = 0

    for imagen in imagenes:
        enlazadas = _guias_con_fotos(guias, imagen["destino"])
        if not enlazadas:
            continue
        imagen_id = oid_fijo(f"chunk_imagenes:{imagen['archivo']}")
        campos = {
            "guia_id": id_guia[enlazadas[0]["clave"]],  # la guía principal; las demás la referencian desde guias.imagenes
            "destino_id": destinos[imagen["destino"]],
            "url": imagen["url"],
            "miniatura_url": imagen["miniatura_url"],
            "pie": imagen["pie"],
            "autor": imagen["autor"],
            "licencia": imagen["licencia"],
            "fuente_url": imagen["fuente_url"],
        }
        cambios: dict[str, Any] = {"$set": campos}
        if imagen_id not in anteriores:
            cambios["$setOnInsert"] = {"estado": "pendiente", "fecha_ingesta": ahora}
            nuevas += 1
        elif anteriores[imagen_id] != imagen["url"]:
            # Otra url es otra foto: el vector anterior ya no sirve y la imagen vuelve a la cola.
            cambios["$set"] = {**campos, "estado": "pendiente", "fecha_ingesta": ahora}
            cambios["$unset"] = {"embedding": "", "modelo": "", "error_msg": ""}
        db["chunk_imagenes"].update_one({"_id": imagen_id}, cambios, upsert=True)

        copia = {k: imagen[k] for k in ("miniatura_url", "url", "pie", "autor", "licencia")}
        for guia in enlazadas:
            if len(copias[guia["clave"]]) < MAXIMO_IMAGENES_POR_GUIA:
                copias[guia["clave"]].append({"imagen_id": imagen_id, **copia})

    for guia in guias:
        db["guias"].replace_one({"_id": id_guia[guia["clave"]]}, {
            "titulo": guia["titulo"],
            "idioma": guia["idioma"],
            "fecha": datetime.fromisoformat(guia["fecha"]),
            "contenido": guia["contenido"],
            "destino_id": destinos[guia["destino"]],
            "destino_nombre": guia["destino"],
            "etiquetas": guia["etiquetas"],
            "fuente": guia["fuente"],
            "imagenes": copias[guia["clave"]],
        }, upsert=True)

    return {
        "guias": len(guias),
        "idiomas": len({g["idioma"] for g in guias}),
        "imagenes": len(imagenes),
        "imagenes_nuevas": nuevas,
        "guias_con_imagenes": sum(1 for lista in copias.values() if lista),
    }


def main() -> int:
    if not settings.mongo_configurado:
        print("Completa MONGO_URI y MONGO_DB_NAME en backend/.env antes de cargar el corpus.")
        return 1
    guias, imagenes = leer_corpus()
    cliente = MongoClient(settings.mongo_uri)
    try:
        resumen = cargar_corpus(cliente[settings.mongo_db_name], guias, imagenes)
    except WriteError as error:
        print(f"Un documento no cumple el validador: {error.details}")
        return 1
    except (PyMongoError, ValueError) as error:
        print(f"No se pudo cargar el corpus: {error}")
        return 1
    finally:
        cliente.close()
    print(f"Corpus cargado en {settings.mongo_db_name} (sin duplicar):")
    print(f"  guías      {resumen['guias']} en {resumen['idiomas']} idiomas; {resumen['guias_con_imagenes']} con imágenes")
    print(f"  imágenes   {resumen['imagenes']} ({resumen['imagenes_nuevas']} nuevas, pendientes de vectorizar)")
    print("Siguiente paso: python -m app.ingesta_chunks y python -m app.ingesta_imagenes")
    return 0


if __name__ == "__main__":
    sys.exit(main())
