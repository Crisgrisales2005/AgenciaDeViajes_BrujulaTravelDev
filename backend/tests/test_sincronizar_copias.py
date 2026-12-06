"""HU-DAT-003: sincronización de nombres copiados (mongomock síncrono, como el script)."""

from datetime import datetime

import mongomock
import pytest
from bson import ObjectId

from app.cargar_datos import cargar
from app.sincronizar_copias import sincronizar


@pytest.fixture
def base():
    db = mongomock.MongoClient()["brujula_sincronizacion"]
    cargar(db)
    return db


def _guia(db, destino: dict, nombre_copiado: str) -> ObjectId:
    return db["guias"].insert_one({
        "titulo": "Guía", "idioma": "es", "fecha": datetime(2026, 1, 1), "contenido": "Texto.",
        "destino_id": destino["_id"], "destino_nombre": nombre_copiado,
    }).inserted_id


def _chunk(db, destino: dict, nombre_copiado: str) -> ObjectId:
    return db["chunks"].insert_one({
        "doc_id": ObjectId(), "chunk_index": 0, "chunk_texto": "Texto.",
        "metadatos": {"idioma": "es", "fecha": datetime(2026, 1, 1), "destino_id": destino["_id"],
                      "destino_nombre": nombre_copiado},
    }).inserted_id


def test_con_los_datos_recien_cargados_no_hay_nada_que_corregir(base):
    assert sincronizar(base) == {"guias": 0, "chunks": 0, "paquetes": 0}


def test_renombrar_un_destino_actualiza_guias_chunks_y_paquetes(base):
    cartagena = base["destinos"].find_one({"nombre": "Cartagena de Indias"})
    otro = base["destinos"].find_one({"nombre": "Medellín"})
    _guia(base, cartagena, "Cartagena de Indias")
    _guia(base, cartagena, "Cartagena de Indias")
    guia_otro = _guia(base, otro, "Medellín")
    _chunk(base, cartagena, "Cartagena de Indias")
    paquetes_con_cartagena = base["paquetes"].count_documents({"destinos.destino_id": cartagena["_id"]})
    assert paquetes_con_cartagena >= 1

    base["destinos"].update_one({"_id": cartagena["_id"]}, {"$set": {"nombre": "Cartagena"}})
    actualizados = sincronizar(base)

    assert actualizados == {"guias": 2, "chunks": 1, "paquetes": paquetes_con_cartagena}
    assert base["guias"].count_documents({"destino_nombre": "Cartagena de Indias"}) == 0
    assert base["chunks"].count_documents({"metadatos.destino_nombre": "Cartagena de Indias"}) == 0
    assert base["paquetes"].count_documents({"destinos.nombre": "Cartagena de Indias"}) == 0
    assert base["paquetes"].count_documents({"destinos.nombre": "Cartagena"}) == paquetes_con_cartagena
    assert base["guias"].find_one({"_id": guia_otro})["destino_nombre"] == "Medellín"  # las demás no cambian


def test_solo_cambia_el_destino_renombrado_dentro_del_paquete(base):
    paquete = base["paquetes"].find_one({"nombre": "Eje Cafetero y Medellín"})  # Medellín y Salento
    salento_id = paquete["destinos"][1]["destino_id"]

    base["destinos"].update_one({"_id": salento_id}, {"$set": {"nombre": "Salento (Quindío)"}})
    sincronizar(base)

    nombres = [d["nombre"] for d in base["paquetes"].find_one({"_id": paquete["_id"]})["destinos"]]
    assert nombres == ["Medellín", "Salento (Quindío)"]


def test_renombrar_un_hotel_actualiza_los_paquetes_que_lo_incluyen(base):
    hotel = base["hoteles"].find_one({"nombre": "Hotel Eterna Primavera"})
    con_hotel = base["paquetes"].count_documents({"hoteles.hotel_id": hotel["_id"]})

    base["hoteles"].update_one({"_id": hotel["_id"]}, {"$set": {"nombre": "Hotel Primavera Medellín"}})
    actualizados = sincronizar(base)

    assert actualizados["paquetes"] == con_hotel >= 1
    assert base["paquetes"].count_documents({"hoteles.nombre": "Hotel Eterna Primavera"}) == 0


def test_las_reservas_conservan_el_nombre_y_el_precio_pactados(base):
    paquete = base["paquetes"].find_one({"nombre": "Cartagena Colonial"})
    antes = list(base["reservas"].find({"paquete_id": paquete["_id"]}, {"paquete_nombre": 1, "precio_pactado": 1}))
    assert antes

    base["paquetes"].update_one({"_id": paquete["_id"]}, {"$set": {"nombre": "Cartagena 2027", "precio": 2_100_000}})
    sincronizar(base)

    despues = list(base["reservas"].find({"paquete_id": paquete["_id"]}, {"paquete_nombre": 1, "precio_pactado": 1}))
    assert despues == antes
    assert all(r["paquete_nombre"] == "Cartagena Colonial" and r["precio_pactado"] == 1_850_000 for r in despues)


def test_ejecutarla_otra_vez_no_cambia_nada(base):
    cartagena = base["destinos"].find_one({"nombre": "Cartagena de Indias"})
    _guia(base, cartagena, "Nombre viejo")
    base["destinos"].update_one({"_id": cartagena["_id"]}, {"$set": {"nombre": "Cartagena"}})

    primera = sincronizar(base)
    estado = list(base["paquetes"].find()) + list(base["guias"].find())
    segunda = sincronizar(base)

    assert primera["guias"] == 1 and primera["paquetes"] >= 1
    assert segunda == {"guias": 0, "chunks": 0, "paquetes": 0}
    assert list(base["paquetes"].find()) + list(base["guias"].find()) == estado
