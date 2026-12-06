"""HU-RES-002 (ventas por agente) y HU-RES-003 (destinos mejor calificados)."""

from datetime import datetime

import pytest

from tests.conftest import insertar

# Semilla: AG-001 vende r1 (confirmada), r7 y r9 (completadas); r3 está pendiente y no suma.
# AG-002 vende r2 (pagada), r5 y r8 (confirmadas). AG-003 vende r4 (pagada); r6 está cancelada.


def _resumen(filas: list[dict]) -> list[tuple]:
    return [(f["codigo"], f["numero_reservas"], f["total_vendido"]) for f in filas]


# ───────────── HU-RES-002 ─────────────


def test_ventas_por_agente_de_mayor_a_menor(client, semilla):
    respuesta = client.get("/api/reportes/ventas")

    assert respuesta.status_code == 200
    filas = respuesta.json()
    assert _resumen(filas) == [
        ("AG-001", 3, 3_700_000 + 3_700_000 + 3_300_000),
        ("AG-003", 1, 7_200_000),  # la cancelada (r6) no suma
        ("AG-002", 3, 2_950_000 + 1_280_000 + 2_400_000),
    ]
    assert set(filas[0]) == {"agente_id", "codigo", "nombre", "numero_reservas", "total_vendido"}
    assert filas[0]["nombre"] == "Marcela Ríos"


def test_agente_sin_ventas_aparece_con_cero(client, db, semilla):
    insertar(db, "agentes", codigo="AG-004", nombre="Nuevo Agente", email="nuevo@brujulatravel.example", sede="Cali")

    filas = client.get("/api/reportes/ventas").json()

    assert filas[-1]["codigo"] == "AG-004"
    assert (filas[-1]["numero_reservas"], filas[-1]["total_vendido"]) == (0, 0)


def test_rango_de_fechas_sobre_la_fecha_de_reserva(client, semilla):
    noviembre = client.get("/api/reportes/ventas", params={"desde": "2026-11-01", "hasta": "2026-11-30"}).json()
    un_dia = client.get("/api/reportes/ventas", params={"desde": "2026-11-10", "hasta": "2026-11-10"}).json()
    solo_desde = client.get("/api/reportes/ventas", params={"desde": "2026-12-01"}).json()

    assert _resumen(noviembre) == [
        ("AG-003", 1, 7_200_000),
        ("AG-002", 2, 2_950_000 + 1_280_000),  # r8 es del 1 de diciembre
        ("AG-001", 1, 3_700_000),  # r7 y r9 son de julio y agosto
    ]
    # 'hasta' incluye todo el día: r1 se reservó el 10 de noviembre a las 10:15.
    assert _resumen(un_dia)[0] == ("AG-001", 1, 3_700_000)
    assert _resumen(solo_desde)[0] == ("AG-002", 1, 2_400_000)


def test_rango_invertido_o_fecha_invalida_responde_422(client, semilla):
    invertido = client.get("/api/reportes/ventas", params={"desde": "2026-12-01", "hasta": "2026-11-01"})

    assert invertido.status_code == 422 and invertido.json()["error"] == "consulta_invalida"
    assert client.get("/api/reportes/ventas", params={"desde": "ayer"}).status_code == 422


def test_ventas_se_calculan_con_una_sola_agregacion(client, semilla, espia):
    client.get("/api/reportes/ventas")

    assert espia.operaciones == [("agentes", "aggregate")]


# ───────────── HU-RES-003 ─────────────


def test_ranking_por_calificacion_y_desempate_por_total(client, semilla):
    respuesta = client.get("/api/reportes/destinos-top")

    assert respuesta.status_code == 200
    filas = respuesta.json()
    assert [(f["nombre"], f["calificacion_promedio"], f["total_resenas"]) for f in filas] == [
        ("Parque Tayrona", 5.0, 1),
        ("Salento", 5.0, 1),
        ("San Andrés", 4.5, 2),
        ("Cartagena de Indias", 4.3, 3),  # 4.333...
        ("Santa Marta", 4.0, 1),
        ("Medellín", 3.5, 2),
        ("Bogotá", 3.0, 1),
    ]  # Villa de Leyva, Cali y Leticia no tienen reseñas
    assert set(filas[0]) == {"destino_id", "nombre", "calificacion_promedio", "total_resenas"}


def test_desempata_por_numero_de_resenas(client, db):
    insertar(db, "destinos", nombre="Pocas", descripcion="d", ubicacion={"pais": "Colombia"},
             calificacion_promedio=4.0, total_resenas=2)
    insertar(db, "destinos", nombre="Muchas", descripcion="d", ubicacion={"pais": "Colombia"},
             calificacion_promedio=4.0, total_resenas=9)

    filas = client.get("/api/reportes/destinos-top").json()

    assert [f["nombre"] for f in filas] == ["Muchas", "Pocas"]


def test_limit_por_defecto_10_y_configurable(client, db):
    for numero in range(12):
        insertar(db, "destinos", nombre=f"Destino {numero:02d}", descripcion="d", ubicacion={"pais": "Colombia"},
                 calificacion_promedio=3.0, total_resenas=1)

    assert len(client.get("/api/reportes/destinos-top").json()) == 10
    assert len(client.get("/api/reportes/destinos-top", params={"limit": 3}).json()) == 3
    assert client.get("/api/reportes/destinos-top", params={"limit": 0}).status_code == 422
    assert client.get("/api/reportes/destinos-top", params={"limit": 51}).status_code == 422


@pytest.mark.parametrize(
    ("guardado", "mostrado"),
    [(4.25, 4.3), (4.349999, 4.3), (3.95, 4.0), (5.000000001, 5.0), (0.9999999, 1.0), (1.04, 1.0)],
)
def test_un_decimal_y_siempre_entre_1_y_5(client, db, guardado, mostrado):
    insertar(db, "destinos", nombre="X", descripcion="d", ubicacion={"pais": "Colombia"},
             calificacion_promedio=guardado, total_resenas=3)

    assert client.get("/api/reportes/destinos-top").json()[0]["calificacion_promedio"] == mostrado


def test_lee_solo_los_destinos_sin_recorrer_las_resenas(client, semilla, espia):
    client.get("/api/reportes/destinos-top")

    assert espia.operaciones == [("destinos", "find")]


def test_una_resena_nueva_se_refleja_en_el_ranking(client, semilla):
    bogota = semilla["destinos"].find_one({"nombre": "Bogotá"})
    usuario = semilla["usuarios"].find_one({"documento": "CC-1000000002"})

    client.post("/api/resenas", json={"usuario_id": str(usuario["_id"]), "destino_id": str(bogota["_id"]),
                                      "calificacion": 5})

    fila = next(f for f in client.get("/api/reportes/destinos-top").json() if f["nombre"] == "Bogotá")
    assert (fila["calificacion_promedio"], fila["total_resenas"]) == (4.0, 2)
    assert semilla["destinos"].find_one({"_id": bogota["_id"]})["total_resenas"] == 2
    assert isinstance(semilla["resenas"].find_one({"destino_id": bogota["_id"]}, sort=[("fecha", -1)])["fecha"],
                      datetime)
