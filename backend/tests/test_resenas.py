"""HU-RES-001 (reseñas de un destino) y HU-RES-006 (publicación de reseñas)."""

from datetime import UTC, datetime

import pytest
from bson import ObjectId

from tests.conftest import insertar


def _destino(semilla, nombre: str) -> dict:
    return semilla["destinos"].find_one({"nombre": nombre})


def _usuario(semilla, documento: str = "CC-1000000002") -> dict:
    return semilla["usuarios"].find_one({"documento": documento})


def _hoy() -> str:
    return datetime.now(UTC).date().isoformat()


# ───────────── HU-RES-001 ─────────────


def test_resenas_de_la_mas_reciente_a_la_mas_antigua(client, semilla):
    cartagena = _destino(semilla, "Cartagena de Indias")

    respuesta = client.get(f"/api/destinos/{cartagena['_id']}/resenas")

    assert respuesta.status_code == 200
    resenas = respuesta.json()
    assert [r["fecha"] for r in resenas] == ["2026-10-02", "2026-09-20", "2026-09-15"]
    for resena in resenas:
        assert 1 <= resena["calificacion"] <= 5 and resena["comentario"]
        assert resena["destino_id"] == str(cartagena["_id"]) and "_id" not in resena


def test_pagina_20_por_defecto_maximo_50_y_paginas_sin_repetir(client, db):
    destino = insertar(db, "destinos", nombre="Leticia", descripcion="Amazonas.", ubicacion={"pais": "Colombia"})
    misma_fecha = datetime(2026, 10, 1, 12, 0)  # empates: el _id decide el orden
    for numero in range(25):
        insertar(db, "resenas", usuario_id=ObjectId(), destino_id=destino["_id"], fecha=misma_fecha,
                 calificacion=4, comentario=f"Reseña {numero}")
    url = f"/api/destinos/{destino['_id']}/resenas"

    primera = client.get(url).json()
    segunda = client.get(url, params={"skip": 20}).json()

    assert len(primera) == 20 and len(segunda) == 5
    assert len({r["id"] for r in primera + segunda}) == 25
    assert len(client.get(url, params={"limit": 50}).json()) == 25
    assert client.get(url, params={"limit": 51}).status_code == 422
    assert client.get(url, params={"skip": -1}).status_code == 422


def test_destino_inexistente_404_sin_resenas_lista_vacia_id_invalido_422(client, semilla):
    sin_resenas = _destino(semilla, "Leticia")

    assert client.get(f"/api/destinos/{ObjectId()}/resenas").status_code == 404
    vacia = client.get(f"/api/destinos/{sin_resenas['_id']}/resenas")
    assert vacia.status_code == 200 and vacia.json() == []
    assert client.get("/api/destinos/abc/resenas").json()["error"] == "identificador_invalido"


def test_solo_consulta_las_resenas_de_ese_destino(client, semilla, espia):
    cartagena = _destino(semilla, "Cartagena de Indias")

    client.get(f"/api/destinos/{cartagena['_id']}/resenas")

    # Una lectura para el 404 y una consulta filtrada por destino (el índice destino_id + fecha).
    assert espia.operaciones == [("destinos", "find_one"), ("resenas", "find")]


# ───────────── HU-RES-006 ─────────────


def test_publica_la_resena_con_fecha_del_servidor(client, semilla):
    usuario, cartagena = _usuario(semilla), _destino(semilla, "Cartagena de Indias")

    respuesta = client.post("/api/resenas", json={
        "usuario_id": str(usuario["_id"]), "destino_id": str(cartagena["_id"]),
        "calificacion": 5, "comentario": "  Volvería sin dudarlo.  ", "fecha": "2020-01-01",
    })

    assert respuesta.status_code == 201
    resena = respuesta.json()
    assert resena["fecha"] == _hoy()  # la del cliente se ignora
    assert resena["comentario"] == "Volvería sin dudarlo."
    guardada = semilla["resenas"].find_one({"_id": ObjectId(resena["id"])})
    assert isinstance(guardada["fecha"], datetime) and guardada["destino_id"] == cartagena["_id"]


def test_actualiza_el_promedio_sin_recalcular_todas_las_resenas(client, semilla, espia):
    usuario, cartagena = _usuario(semilla), _destino(semilla, "Cartagena de Indias")
    assert cartagena["total_resenas"] == 3  # 5, 4 y 4

    client.post("/api/resenas", json={
        "usuario_id": str(usuario["_id"]), "destino_id": str(cartagena["_id"]), "calificacion": 5,
    })

    destino = _destino(semilla, "Cartagena de Indias")
    assert destino["total_resenas"] == 4
    assert destino["calificacion_promedio"] == pytest.approx((5 + 4 + 4 + 5) / 4)
    # Nunca lee la colección de reseñas: solo inserta la nueva.
    assert [op for op in espia.operaciones if op[0] == "resenas"] == [("resenas", "insert_one")]
    assert ("destinos", "update_one") in espia.operaciones


def test_varias_publicaciones_coinciden_con_el_promedio_real(client, semilla):
    usuario, leticia = _usuario(semilla), _destino(semilla, "Leticia")  # empieza sin reseñas
    for calificacion in (3, 5, 4, 1, 5, 2):
        assert client.post("/api/resenas", json={
            "usuario_id": str(usuario["_id"]), "destino_id": str(leticia["_id"]), "calificacion": calificacion,
        }).status_code == 201

    destino = _destino(semilla, "Leticia")
    guardadas = [r["calificacion"] for r in semilla["resenas"].find({"destino_id": leticia["_id"]})]
    assert destino["total_resenas"] == len(guardadas) == 6
    assert destino["calificacion_promedio"] == pytest.approx(sum(guardadas) / len(guardadas))


@pytest.mark.parametrize("calificacion", [0, 6, 4.5, "4", True, None, -1])
def test_calificacion_fuera_de_1_a_5_o_no_entera_responde_422(client, semilla, calificacion):
    usuario, cartagena = _usuario(semilla), _destino(semilla, "Cartagena de Indias")
    antes = semilla["resenas"].count_documents({})

    respuesta = client.post("/api/resenas", json={
        "usuario_id": str(usuario["_id"]), "destino_id": str(cartagena["_id"]), "calificacion": calificacion,
    })

    assert respuesta.status_code == 422
    assert semilla["resenas"].count_documents({}) == antes
    assert _destino(semilla, "Cartagena de Indias")["total_resenas"] == 3


def test_comentario_maximo_2000_caracteres(client, semilla):
    usuario, cartagena = _usuario(semilla), _destino(semilla, "Cartagena de Indias")
    cuerpo = {"usuario_id": str(usuario["_id"]), "destino_id": str(cartagena["_id"]), "calificacion": 4}

    assert client.post("/api/resenas", json={**cuerpo, "comentario": "a" * 2001}).status_code == 422
    assert client.post("/api/resenas", json={**cuerpo, "comentario": "a" * 2000}).status_code == 201


def test_si_falta_el_usuario_o_el_destino_dice_cual_y_no_cambia_nada(client, semilla):
    usuario, cartagena = _usuario(semilla), _destino(semilla, "Cartagena de Indias")
    antes = semilla["resenas"].count_documents({})

    sin_usuario = client.post("/api/resenas", json={
        "usuario_id": str(ObjectId()), "destino_id": str(cartagena["_id"]), "calificacion": 4,
    })
    sin_destino = client.post("/api/resenas", json={
        "usuario_id": str(usuario["_id"]), "destino_id": str(ObjectId()), "calificacion": 4,
    })
    id_invalido = client.post("/api/resenas", json={
        "usuario_id": "xyz", "destino_id": str(cartagena["_id"]), "calificacion": 4,
    })

    assert sin_usuario.status_code == 404 and "usuario" in sin_usuario.json()["mensaje"]
    assert sin_destino.status_code == 404 and "destino" in sin_destino.json()["mensaje"]
    assert id_invalido.status_code == 422
    assert semilla["resenas"].count_documents({}) == antes
    assert _destino(semilla, "Cartagena de Indias")["total_resenas"] == 3
