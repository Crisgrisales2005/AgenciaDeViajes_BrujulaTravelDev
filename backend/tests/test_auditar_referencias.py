"""HU-DAT-004: auditoría de referencias."""

from datetime import datetime

import mongomock
import pytest
from bson import ObjectId

from app import auditar_referencias
from app.auditar_referencias import REFERENCIAS, auditar
from app.cargar_datos import cargar
from tests.conftest import EspiaDeBase

ESCRITURAS = {"insert_one", "insert_many", "update_one", "update_many", "replace_one", "delete_one",
              "delete_many", "bulk_write", "find_one_and_update", "find_one_and_delete", "drop"}


@pytest.fixture
def base():
    db = mongomock.MongoClient()["brujula_auditoria"]
    cargar(db)
    return db


def test_revisa_todas_las_referencias_que_pide_la_hu():
    nombres = {r.nombre for r in REFERENCIAS}
    for esperada in [
        "guias.destino_id → destinos", "hoteles.destino_id → destinos",
        "reservas.usuario_id → usuarios", "reservas.agente_id → agentes", "reservas.paquete_id → paquetes",
        "resenas.usuario_id → usuarios", "resenas.destino_id → destinos",
        "incidentes.reserva_id → reservas", "incidentes.usuario_id → usuarios",
        "incidentes.solucion.agente_id → agentes", "chunks.doc_id → guias",
    ]:
        assert esperada in nombres


def test_los_datos_cargados_no_tienen_referencias_rotas(base):
    assert all(documentos == [] for documentos in auditar(base).values())


def test_reporta_por_coleccion_cuantas_y_cuales_estan_rotas(base):
    fantasma = ObjectId()
    reserva = base["reservas"].find_one({"estado": "pagada"})
    base["reservas"].update_one({"_id": reserva["_id"]}, {"$set": {"agente_id": fantasma}})
    resena = base["resenas"].insert_one({"usuario_id": ObjectId(), "destino_id": fantasma, "fecha": datetime(2026, 1, 1),
                                         "calificacion": 4}).inserted_id
    paquete = base["paquetes"].find_one({"nombre": "Cartagena Colonial"})
    base["paquetes"].update_one({"_id": paquete["_id"]}, {"$push": {"hoteles": {"hotel_id": fantasma, "nombre": "X"}}})
    chunk = base["chunks"].insert_one({"doc_id": fantasma, "chunk_index": 0}).inserted_id

    resultado = auditar(base)

    assert resultado["reservas.agente_id → agentes"] == [{"_id": reserva["_id"], "referencia": fantasma}]
    assert [d["_id"] for d in resultado["resenas.usuario_id → usuarios"]] == [resena]
    assert [d["_id"] for d in resultado["resenas.destino_id → destinos"]] == [resena]
    assert resultado["paquetes.hoteles.hotel_id → hoteles"] == [{"_id": paquete["_id"], "referencia": fantasma}]
    assert [d["_id"] for d in resultado["chunks.doc_id → guias"]] == [chunk]
    assert resultado["reservas.usuario_id → usuarios"] == []


def test_una_solucion_ausente_no_es_una_referencia_rota(base):
    assert base["incidentes"].count_documents({"estado": "abierto"}) >= 1
    assert auditar(base)["incidentes.solucion.agente_id → agentes"] == []


def test_solo_lee(base):
    espia = EspiaDeBase(base)

    auditar(espia)

    assert espia.operaciones and not {operacion for _, operacion in espia.operaciones} & ESCRITURAS


def test_termina_con_codigo_distinto_de_cero_si_hay_problemas(base, monkeypatch, capsys):
    class ClienteFalso:
        def __getitem__(self, _nombre):
            return base

        def close(self):
            pass

    monkeypatch.setattr(auditar_referencias, "MongoClient", lambda *_args, **_kwargs: ClienteFalso())
    monkeypatch.setattr(type(auditar_referencias.settings), "mongo_configurado", property(lambda _self: True))

    assert auditar_referencias.main() == 0
    base["resenas"].insert_one({"usuario_id": ObjectId(), "destino_id": ObjectId(), "calificacion": 3})
    assert auditar_referencias.main() == 1
    assert "2 referencia(s) rota(s)" in capsys.readouterr().out
