"""HU-RES-004 (incidentes de un usuario) y HU-RES-005 (soluciones de un agente)."""

from datetime import datetime

from bson import ObjectId

from tests.conftest import insertar


def _usuario(semilla, documento: str) -> dict:
    return semilla["usuarios"].find_one({"documento": documento})


def _agente(semilla, codigo: str) -> dict:
    return semilla["agentes"].find_one({"codigo": codigo})


# ───────────── HU-RES-004 ─────────────


def test_incidentes_del_usuario_del_mas_reciente_al_mas_antiguo(client, semilla):
    carlos = _usuario(semilla, "CC-1000000003")

    respuesta = client.get(f"/api/usuarios/{carlos['_id']}/incidentes")

    assert respuesta.status_code == 200
    incidentes = respuesta.json()
    assert [(i["tipo"], i["fecha_reporte"]) for i in incidentes] == [
        ("itinerario", "2026-11-20"),
        ("alojamiento", "2026-09-11"),
    ]
    for incidente in incidentes:
        assert {"id", "reserva_id", "tipo", "descripcion", "prioridad", "estado", "fecha_reporte"} <= set(incidente)
        assert "_id" not in incidente and "usuario_id" not in incidente


def test_resuelto_trae_la_solucion_y_abierto_no(client, semilla):
    carlos, laura = _usuario(semilla, "CC-1000000003"), _usuario(semilla, "CC-1000000002")
    ag003 = _agente(semilla, "AG-003")

    resuelto = client.get(f"/api/usuarios/{carlos['_id']}/incidentes").json()[0]
    abierto = client.get(f"/api/usuarios/{laura['_id']}/incidentes").json()[0]

    assert resuelto["estado"] == "resuelto"
    assert resuelto["solucion"] == {
        "agente_id": str(ag003["_id"]),
        "descripcion": "Se movió la visita a Guatapé al día 2 sin costo adicional.",
        "fecha": "2026-11-21",
    }
    assert abierto["estado"] == "abierto" and "solucion" not in abierto


def test_pagina_con_skip_y_limit(client, semilla):
    carlos = _usuario(semilla, "CC-1000000003")
    url = f"/api/usuarios/{carlos['_id']}/incidentes"

    segunda = client.get(url, params={"skip": 1, "limit": 1}).json()

    assert [i["tipo"] for i in segunda] == ["alojamiento"]
    assert client.get(url, params={"limit": 51}).status_code == 422
    assert client.get(url, params={"skip": -1}).status_code == 422


def test_usuario_inexistente_404_sin_incidentes_lista_vacia(client, semilla):
    jorge = _usuario(semilla, "CC-1000000005")

    assert client.get(f"/api/usuarios/{ObjectId()}/incidentes").status_code == 404
    vacia = client.get(f"/api/usuarios/{jorge['_id']}/incidentes")
    assert vacia.status_code == 200 and vacia.json() == []
    assert client.get("/api/usuarios/abc/incidentes").status_code == 422


def test_consulta_solo_los_incidentes_de_ese_usuario(client, semilla, espia):
    carlos = _usuario(semilla, "CC-1000000003")

    client.get(f"/api/usuarios/{carlos['_id']}/incidentes")

    # Una lectura para el 404 y una consulta por usuario (índice usuario_id + fecha_reporte).
    assert espia.operaciones == [("usuarios", "find_one"), ("incidentes", "find")]


# ───────────── HU-RES-005 ─────────────


def _incidente(db, *, agente_id=None, fecha_solucion=None, estado="resuelto", tipo="otro"):
    campos = {
        "reserva_id": ObjectId(), "usuario_id": ObjectId(), "tipo": tipo, "descripcion": "Detalle.",
        "fecha_reporte": datetime(2026, 1, 1), "prioridad": "media", "estado": estado,
    }
    if estado == "resuelto":
        campos["solucion"] = {"agente_id": agente_id, "descripcion": f"Solución {tipo}.", "fecha": fecha_solucion}
    return insertar(db, "incidentes", **campos)


def test_solo_los_resueltos_por_ese_agente_por_fecha_de_solucion(client, db, semilla):
    ag001, ag002 = _agente(semilla, "AG-001"), _agente(semilla, "AG-002")
    _incidente(db, agente_id=ag001["_id"], fecha_solucion=datetime(2026, 10, 5), tipo="octubre")
    _incidente(db, agente_id=ag001["_id"], fecha_solucion=datetime(2026, 11, 30), tipo="noviembre")
    _incidente(db, agente_id=ag002["_id"], fecha_solucion=datetime(2026, 12, 1), tipo="de-otro-agente")
    _incidente(db, estado="abierto", tipo="abierto")

    respuesta = client.get(f"/api/agentes/{ag001['_id']}/soluciones")

    assert respuesta.status_code == 200
    soluciones = respuesta.json()
    assert [(s["tipo"], s["fecha_solucion"]) for s in soluciones] == [
        ("noviembre", "2026-11-30"),
        ("octubre", "2026-10-05"),
        ("alojamiento", "2026-09-12"),  # el de la semilla
    ]
    assert set(soluciones[2]) == {
        "incidente_id", "reserva_id", "tipo", "prioridad", "fecha_reporte", "fecha_solucion", "solucion",
    }
    assert soluciones[2]["solucion"].startswith("Se cambió a la habitación reservada")
    assert soluciones[2]["fecha_reporte"] == "2026-09-11"


def test_pagina_las_soluciones(client, db, semilla):
    ag001 = _agente(semilla, "AG-001")
    for dia in range(1, 6):
        _incidente(db, agente_id=ag001["_id"], fecha_solucion=datetime(2026, 10, dia), tipo=f"dia-{dia}")
    url = f"/api/agentes/{ag001['_id']}/soluciones"

    pagina = client.get(url, params={"skip": 1, "limit": 2}).json()

    assert [s["tipo"] for s in pagina] == ["dia-4", "dia-3"]
    assert client.get(url, params={"limit": 51}).status_code == 422


def test_el_nombre_del_agente_solo_si_se_pide(client, semilla, espia):
    ag001 = _agente(semilla, "AG-001")
    url = f"/api/agentes/{ag001['_id']}/soluciones"

    sin_nombre = client.get(url).json()
    operaciones_sin_nombre = list(espia.operaciones)
    espia.operaciones.clear()
    con_nombre = client.get(url, params={"incluir_agente": True}).json()

    assert "agente_nombre" not in sin_nombre[0]
    assert operaciones_sin_nombre == [("incidentes", "find")]  # una sola consulta, sin leer agentes
    assert con_nombre[0]["agente_nombre"] == "Marcela Ríos"
    assert espia.operaciones == [("agentes", "find_one"), ("incidentes", "find")]


def test_agente_inexistente_404_sin_soluciones_lista_vacia(client, db, semilla):
    nuevo = insertar(db, "agentes", codigo="AG-009", nombre="Sin casos", email="sin.casos@brujulatravel.example",
                     sede="Cali")
    no_existe = ObjectId()

    assert client.get(f"/api/agentes/{no_existe}/soluciones").status_code == 404
    assert client.get(f"/api/agentes/{no_existe}/soluciones", params={"incluir_agente": True}).status_code == 404
    vacia = client.get(f"/api/agentes/{nuevo['_id']}/soluciones")
    assert vacia.status_code == 200 and vacia.json() == []
    assert client.get("/api/agentes/abc/soluciones").status_code == 422
