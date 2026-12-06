"""HU-DAT-001: datos base de prueba (sobre mongomock; los validadores reales se verifican en Atlas)."""

import mongomock
import pytest

from app import datos_semilla as datos
from app.cargar_datos import cargar

MINIMOS = {"destinos": 5, "agentes": 3, "usuarios": 5, "paquetes": 5, "reservas": 8, "resenas": 10, "incidentes": 3}


@pytest.fixture
def base():
    return mongomock.MongoClient()["brujula_pruebas"]


def _conteos(base) -> dict[str, int]:
    return {nombre: base[nombre].count_documents({}) for nombre in base.list_collection_names()}


def test_carga_el_minimo_sugerido(base):
    cargar(base)

    conteos = _conteos(base)
    for coleccion, minimo in MINIMOS.items():
        assert conteos[coleccion] >= minimo, coleccion
    assert conteos["hoteles"] > 0 and conteos["proveedores"] > 0


def test_ejecutarlo_dos_veces_no_duplica(base):
    cargar(base)
    primera = _conteos(base)
    ids = {c: sorted(d["_id"] for d in base[c].find({}, {"_id": 1})) for c in primera}

    cargar(base)

    assert _conteos(base) == primera
    assert {c: sorted(d["_id"] for d in base[c].find({}, {"_id": 1})) for c in primera} == ids


def test_conserva_documentos_existentes_y_su_id(base):
    existente = base["destinos"].insert_one(
        {"nombre": "Cartagena de Indias", "descripcion": "Texto viejo.", "ubicacion": {"pais": "Colombia"}}
    ).inserted_id
    demo = base["usuarios"].insert_one(
        {"nombre": "Cliente de la agencia", "documento": "CC-1000000001", "fecha_registro": datos.USUARIOS[0]["fecha_registro"],
         "historial_consultas": [{"consulta": "hola", "fecha": datos.USUARIOS[0]["fecha_registro"]}]}
    ).inserted_id

    cargar(base)

    assert base["destinos"].count_documents({"nombre": "Cartagena de Indias"}) == 1
    assert base["destinos"].find_one({"nombre": "Cartagena de Indias"})["_id"] == existente
    assert base["usuarios"].find_one({"_id": demo})["historial_consultas"][0]["consulta"] == "hola"


def test_todas_las_referencias_apuntan_a_documentos_existentes(base):
    cargar(base)

    def ids(coleccion):
        return {d["_id"] for d in base[coleccion].find({}, {"_id": 1})}

    destinos, hoteles, proveedores = ids("destinos"), ids("hoteles"), ids("proveedores")
    usuarios, agentes, paquetes, reservas = ids("usuarios"), ids("agentes"), ids("paquetes"), ids("reservas")

    assert all(h["destino_id"] in destinos for h in base["hoteles"].find())
    for paquete in base["paquetes"].find():
        assert all(d["destino_id"] in destinos for d in paquete["destinos"])
        assert all(h["hotel_id"] in hoteles for h in paquete["hoteles"])
        assert all(t["proveedor_id"] in proveedores for t in paquete["transportes"])
    for reserva in base["reservas"].find():
        assert {reserva["usuario_id"]} <= usuarios and {reserva["agente_id"]} <= agentes
        assert reserva["paquete_id"] in paquetes
    for resena in base["resenas"].find():
        assert resena["usuario_id"] in usuarios and resena["destino_id"] in destinos
    for incidente in base["incidentes"].find():
        assert incidente["reserva_id"] in reservas and incidente["usuario_id"] in usuarios
        if "solucion" in incidente:
            assert incidente["solucion"]["agente_id"] in agentes


def test_las_copias_coinciden_con_el_original(base):
    cargar(base)

    for paquete in base["paquetes"].find():
        for copia in paquete["destinos"]:
            assert base["destinos"].find_one({"_id": copia["destino_id"]})["nombre"] == copia["nombre"]
        for copia in paquete["hoteles"]:
            assert base["hoteles"].find_one({"_id": copia["hotel_id"]})["nombre"] == copia["nombre"]
    for reserva in base["reservas"].find():
        paquete = base["paquetes"].find_one({"_id": reserva["paquete_id"]})
        assert reserva["paquete_nombre"] == paquete["nombre"]
        assert reserva["precio_pactado"] == paquete["precio"]


def test_reglas_de_los_validadores(base):
    cargar(base)

    for paquete in base["paquetes"].find():
        assert len(paquete["itinerario"]) == paquete["duracion"]
        assert [dia["dia"] for dia in paquete["itinerario"]] == list(range(1, paquete["duracion"] + 1))
    for reserva in base["reservas"].find():
        assert reserva["total"] == reserva["precio_pactado"] * len(reserva["pasajeros"])
        assert sum(p["monto"] for p in reserva["pagos"]) <= reserva["total"]
        assert reserva["fecha_viaje"] >= reserva["fecha_reserva"]
    for incidente in base["incidentes"].find():
        assert (incidente["estado"] == "resuelto") == ("solucion" in incidente)


def test_cupos_y_calificaciones_calculados(base):
    cargar(base)

    express = base["paquetes"].find_one({"nombre": "Bogotá Express"})
    cartagena = base["paquetes"].find_one({"nombre": "Cartagena Colonial"})
    assert express["cupos"] == 0  # la reserva de 4 pasajeros llena la capacidad de 4
    assert cartagena["cupos"] == 20 - 2 - 2  # r1 y r7 (completada); ninguna cancelada
    eje = base["paquetes"].find_one({"nombre": "Eje Cafetero y Medellín"})
    assert eje["cupos"] == 14 - 1  # r6 está cancelada y no ocupa cupos

    destino = base["destinos"].find_one({"nombre": "Cartagena de Indias"})
    assert destino["total_resenas"] == 3
    assert destino["calificacion_promedio"] == pytest.approx((5 + 4 + 4) / 3)
    assert "calificacion_promedio" not in base["destinos"].find_one({"nombre": "Leticia"})
