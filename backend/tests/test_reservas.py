"""HU-CAT-003 a HU-CAT-006: consulta, creación, cancelación y pagos de reservas."""

import asyncio
import re

import pytest
from bson import ObjectId

from app.models.reserva import PagoNuevo, ReservaNueva
from app.services import reservas as servicio
from app.services.errors import Conflicto
from tests.conftest import insertar

FECHA = re.compile(r"^\d{4}-\d{2}-\d{2}$")
VIAJE = "2027-02-12"


def _uno(semilla, coleccion: str, **filtro) -> dict:
    return semilla[coleccion].find_one(filtro)


def _pedido(semilla, paquete: str = "Cartagena Colonial", pasajeros: int = 2, **cambios) -> dict:
    datos = {
        "usuario_id": str(_uno(semilla, "usuarios", documento="CC-1000000002")["_id"]),
        "agente_id": str(_uno(semilla, "agentes", codigo="AG-001")["_id"]),
        "paquete_id": str(_uno(semilla, "paquetes", nombre=paquete)["_id"]),
        "fecha_viaje": VIAJE,
        "pasajeros": [{"nombre": f"Pasajero {i}", "documento": f"CC-90{i}"} for i in range(pasajeros)],
    }
    return datos | cambios


def _cupos(semilla, paquete: str = "Cartagena Colonial") -> int:
    return _uno(semilla, "paquetes", nombre=paquete)["cupos"]


# ---------- HU-CAT-003: consulta ----------


def test_lista_de_la_mas_reciente_a_la_mas_antigua(client, semilla):
    respuesta = client.get("/api/reservas?limit=100")

    assert respuesta.status_code == 200
    lista = respuesta.json()
    assert isinstance(lista, list) and len(lista) == semilla["reservas"].count_documents({})
    fechas = [r["fecha_reserva"] for r in lista]
    assert fechas == sorted(fechas, reverse=True)


def test_cada_reserva_trae_lo_que_pide_la_hu_con_fechas_yyyy_mm_dd(client, semilla):
    reserva = client.get("/api/reservas").json()[0]

    for campo in ("estado", "fecha_viaje", "total", "pasajeros", "pagos", "paquete_nombre", "precio_pactado"):
        assert campo in reserva
    assert FECHA.match(reserva["fecha_reserva"]) and FECHA.match(reserva["fecha_viaje"])
    assert all(FECHA.match(pago["fecha"]) for pago in reserva["pagos"])
    assert "_id" not in reserva and isinstance(reserva["usuario_id"], str)


def test_pagina_con_skip_y_limit(client, semilla):
    todas = [r["id"] for r in client.get("/api/reservas?limit=100").json()]

    pagina = [r["id"] for r in client.get("/api/reservas?skip=2&limit=3").json()]

    assert pagina == todas[2:5]
    assert client.get("/api/reservas?limit=0").status_code == 422
    assert client.get("/api/reservas?skip=-1").status_code == 422


def test_detalle_404_y_422(client, semilla):
    existente = _uno(semilla, "reservas", estado="pendiente")

    assert client.get(f"/api/reservas/{existente['_id']}").json()["estado"] == "pendiente"
    assert client.get(f"/api/reservas/{ObjectId()}").status_code == 404
    assert client.get("/api/reservas/abc").status_code == 422


def test_reservas_de_un_usuario_solo_las_suyas_y_ordenadas(client, semilla):
    laura = _uno(semilla, "usuarios", documento="CC-1000000002")

    lista = client.get(f"/api/usuarios/{laura['_id']}/reservas").json()

    assert len(lista) == semilla["reservas"].count_documents({"usuario_id": laura["_id"]}) == 2
    assert {r["usuario_id"] for r in lista} == {str(laura["_id"])}
    assert lista[0]["fecha_reserva"] >= lista[1]["fecha_reserva"]


def test_usuario_sin_reservas_200_vacio_inexistente_404_invalido_422(client, semilla, db):
    nuevo = insertar(db, "usuarios", nombre="Sin viajes", documento="CC-77", fecha_registro=None)

    assert client.get(f"/api/usuarios/{nuevo['_id']}/reservas").json() == []
    assert client.get(f"/api/usuarios/{ObjectId()}/reservas").status_code == 404
    assert client.get("/api/usuarios/nope/reservas").status_code == 422


# ---------- HU-CAT-004: creación ----------


def test_crea_la_reserva_y_descuenta_los_cupos(client, semilla):
    antes = _cupos(semilla)

    respuesta = client.post("/api/reservas", json=_pedido(semilla, pasajeros=3))

    assert respuesta.status_code == 201
    reserva = respuesta.json()
    assert reserva["estado"] == "pendiente"
    assert reserva["paquete_nombre"] == "Cartagena Colonial"
    assert reserva["precio_pactado"] == 1850000
    assert reserva["total"] == 1850000 * 3
    assert reserva["fecha_viaje"] == VIAJE and reserva["pagos"] == []
    assert reserva["saldo_pendiente"] == reserva["total"]
    assert _cupos(semilla) == antes - 3


def test_el_precio_pactado_no_cambia_si_el_paquete_se_actualiza(client, semilla):
    reserva = client.post("/api/reservas", json=_pedido(semilla)).json()
    semilla["paquetes"].update_one({"nombre": "Cartagena Colonial"}, {"$set": {"precio": 9999999}})

    guardada = client.get(f"/api/reservas/{reserva['id']}").json()

    assert guardada["precio_pactado"] == 1850000 and guardada["total"] == 3700000


def test_si_los_cupos_no_alcanzan_409_y_los_cupos_no_cambian(client, semilla):
    antes = _cupos(semilla)

    respuesta = client.post("/api/reservas", json=_pedido(semilla, pasajeros=antes + 1))

    assert respuesta.status_code == 409 and respuesta.json()["error"] == "conflicto"
    assert _cupos(semilla) == antes
    assert client.post("/api/reservas", json=_pedido(semilla, paquete="Bogotá Express", pasajeros=1)).status_code == 409


def test_al_menos_un_pasajero(client, semilla):
    assert client.post("/api/reservas", json=_pedido(semilla, pasajeros=0)).status_code == 422


@pytest.mark.parametrize("campo,mensaje", [("usuario_id", "usuario"), ("agente_id", "agente"), ("paquete_id", "paquete")])
def test_referencia_inexistente_404_indicando_cual(client, semilla, campo, mensaje):
    antes = _cupos(semilla)

    respuesta = client.post("/api/reservas", json=_pedido(semilla, **{campo: str(ObjectId())}))

    assert respuesta.status_code == 404
    assert mensaje in respuesta.json()["mensaje"]
    assert _cupos(semilla) == antes


def test_identificador_con_formato_invalido_422(client, semilla):
    assert client.post("/api/reservas", json=_pedido(semilla, agente_id="123")).status_code == 422


def test_la_fecha_de_viaje_no_puede_ser_anterior_a_la_reserva(client, semilla):
    respuesta = client.post("/api/reservas", json=_pedido(semilla, fecha_viaje="2020-01-01"))

    assert respuesta.status_code == 422


def test_dos_reservas_simultaneas_por_los_ultimos_cupos(semilla, db):
    paquete = _uno(semilla, "paquetes", nombre="San Andrés Mar de Siete Colores")
    semilla["paquetes"].update_one({"_id": paquete["_id"]}, {"$set": {"cupos": 2}})
    pedido = ReservaNueva(**_pedido(semilla, paquete="San Andrés Mar de Siete Colores", pasajeros=2))

    async def ambas():
        return await asyncio.gather(servicio.crear(pedido), servicio.crear(pedido), return_exceptions=True)

    resultados = asyncio.run(ambas())

    assert sum(not isinstance(r, Exception) for r in resultados) == 1
    assert sum(isinstance(r, Conflicto) for r in resultados) == 1
    assert _cupos(semilla, "San Andrés Mar de Siete Colores") == 0


# ---------- HU-CAT-005: cancelación ----------


def test_reservar_y_cancelar_deja_los_cupos_como_al_inicio(client, semilla):
    inicio = _cupos(semilla)
    reserva = client.post("/api/reservas", json=_pedido(semilla, pasajeros=4)).json()
    assert _cupos(semilla) == inicio - 4

    respuesta = client.patch(f"/api/reservas/{reserva['id']}/cancelar")

    assert respuesta.status_code == 200 and respuesta.json()["estado"] == "cancelada"
    assert _cupos(semilla) == inicio


def test_cancelar_dos_veces_409_sin_devolver_cupos_otra_vez(client, semilla):
    reserva = client.post("/api/reservas", json=_pedido(semilla)).json()
    client.patch(f"/api/reservas/{reserva['id']}/cancelar")
    despues = _cupos(semilla)

    respuesta = client.patch(f"/api/reservas/{reserva['id']}/cancelar")

    assert respuesta.status_code == 409
    assert _cupos(semilla) == despues


def test_no_se_cancela_una_reserva_completada(client, semilla):
    completada = _uno(semilla, "reservas", estado="completada")

    respuesta = client.patch(f"/api/reservas/{completada['_id']}/cancelar")

    assert respuesta.status_code == 409
    assert _uno(semilla, "reservas", _id=completada["_id"])["estado"] == "completada"


def test_la_cancelada_conserva_pasajeros_y_pagos(client, semilla):
    confirmada = _uno(semilla, "reservas", estado="confirmada")

    cancelada = client.patch(f"/api/reservas/{confirmada['_id']}/cancelar").json()

    assert len(cancelada["pasajeros"]) == len(confirmada["pasajeros"])
    assert len(cancelada["pagos"]) == len(confirmada["pagos"]) > 0


def test_cancelar_inexistente_404(client, semilla):
    assert client.patch(f"/api/reservas/{ObjectId()}/cancelar").status_code == 404


# ---------- HU-CAT-006: pagos ----------


def _nueva(client, semilla) -> dict:
    return client.post("/api/reservas", json=_pedido(semilla, pasajeros=1)).json()  # total 1.850.000


def test_registra_el_pago_y_devuelve_pagado_y_saldo(client, semilla):
    reserva = _nueva(client, semilla)

    respuesta = client.post(f"/api/reservas/{reserva['id']}/pagos", json={"monto": 850000, "metodo": "pse"})

    assert respuesta.status_code == 201
    actualizada = respuesta.json()
    assert actualizada["pagos"][-1]["monto"] == 850000 and actualizada["pagos"][-1]["metodo"] == "pse"
    assert FECHA.match(actualizada["pagos"][-1]["fecha"])
    assert actualizada["total_pagado"] == 850000 and actualizada["saldo_pendiente"] == 1000000


def test_pago_exacto_al_saldo_se_acepta_y_uno_mas_no(client, semilla):
    reserva = _nueva(client, semilla)
    ruta = f"/api/reservas/{reserva['id']}/pagos"

    assert client.post(ruta, json={"monto": 1850000, "metodo": "efectivo"}).json()["saldo_pendiente"] == 0
    excede = client.post(ruta, json={"monto": 1, "metodo": "efectivo"})

    assert excede.status_code == 409
    assert len(client.get(f"/api/reservas/{reserva['id']}").json()["pagos"]) == 1


@pytest.mark.parametrize("cuerpo", [{"monto": 0, "metodo": "pse"}, {"monto": -5, "metodo": "pse"},
                                    {"monto": 100, "metodo": "bitcoin"}])
def test_monto_mayor_que_cero_y_metodo_permitido(client, semilla, cuerpo):
    reserva = _nueva(client, semilla)

    assert client.post(f"/api/reservas/{reserva['id']}/pagos", json=cuerpo).status_code == 422


def test_no_se_registran_pagos_en_reservas_canceladas(client, semilla):
    cancelada = _uno(semilla, "reservas", estado="cancelada")

    respuesta = client.post(f"/api/reservas/{cancelada['_id']}/pagos", json={"monto": 1000, "metodo": "tarjeta"})

    assert respuesta.status_code == 409
    assert len(_uno(semilla, "reservas", _id=cancelada["_id"])["pagos"]) == len(cancelada["pagos"])


def test_pago_en_reserva_inexistente_404(client, semilla):
    assert client.post(f"/api/reservas/{ObjectId()}/pagos", json={"monto": 10, "metodo": "pse"}).status_code == 404


def test_dos_pagos_simultaneos_no_superan_el_total(client, semilla):
    reserva = _nueva(client, semilla)
    pago = PagoNuevo(monto=1850000, metodo="transferencia")

    async def ambos():
        return await asyncio.gather(
            servicio.registrar_pago(reserva["id"], pago), servicio.registrar_pago(reserva["id"], pago),
            return_exceptions=True,
        )

    resultados = asyncio.run(ambos())

    assert sum(isinstance(r, Conflicto) for r in resultados) == 1
    guardada = _uno(semilla, "reservas", _id=ObjectId(reserva["id"]))
    assert sum(p["monto"] for p in guardada["pagos"]) == guardada["total"]
