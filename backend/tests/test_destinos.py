"""HU-CAT-001: listado y consulta de destinos."""

from bson import ObjectId

from tests.conftest import insertar

CAMPOS_DEL_MODELO = {
    "id",
    "nombre",
    "descripcion",
    "ubicacion",
    "calificacion_promedio",
    "total_resenas",
}


def _cargar(db, *nombres: str) -> list[dict]:
    return [
        insertar(
            db,
            "destinos",
            nombre=nombre,
            descripcion=f"Descripción de {nombre}.",
            ubicacion={"pais": "Colombia", "region": "Caribe"},
        )
        for nombre in nombres
    ]


def test_lista_es_un_arreglo_con_solo_campos_del_modelo(client, db):
    _cargar(db, "Cartagena de Indias", "Santa Marta")

    respuesta = client.get("/api/destinos")

    assert respuesta.status_code == 200
    destinos = respuesta.json()
    assert isinstance(destinos, list) and len(destinos) == 2
    for destino in destinos:
        assert set(destino) == CAMPOS_DEL_MODELO
        assert isinstance(destino["id"], str)
        assert destino["ubicacion"] == {"pais": "Colombia", "region": "Caribe"}
        assert "ciudad" not in destino and "_id" not in destino


def test_sin_destinos_responde_200_y_lista_vacia(client, db):
    respuesta = client.get("/api/destinos")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_region_es_opcional_y_no_se_rellena(client, db):
    insertar(db, "destinos", nombre="Medellín", descripcion="Ciudad.", ubicacion={"pais": "Colombia"})

    destino = client.get("/api/destinos").json()[0]

    assert destino["ubicacion"] == {"pais": "Colombia", "region": None}


def test_incluye_la_calificacion_cuando_existe(client, db):
    insertar(
        db,
        "destinos",
        nombre="Salento",
        descripcion="Eje cafetero.",
        ubicacion={"pais": "Colombia"},
        calificacion_promedio=4.5,
        total_resenas=2,
    )

    destino = client.get("/api/destinos").json()[0]

    assert destino["calificacion_promedio"] == 4.5
    assert destino["total_resenas"] == 2


def test_pagina_con_skip_y_limit_en_orden_por_nombre(client, db):
    _cargar(db, "Leticia", "Bogotá", "Cali", "Salento", "Medellín")

    todos = [d["nombre"] for d in client.get("/api/destinos").json()]
    pagina = [d["nombre"] for d in client.get("/api/destinos?skip=1&limit=2").json()]

    assert todos == ["Bogotá", "Cali", "Leticia", "Medellín", "Salento"]
    assert pagina == ["Cali", "Leticia"]


def test_paginacion_invalida_responde_422(client, db):
    for consulta in ("skip=-1", "limit=0", "limit=101", "limit=abc"):
        assert client.get(f"/api/destinos?{consulta}").status_code == 422, consulta


def test_detalle_devuelve_un_destino(client, db):
    cartagena, _ = _cargar(db, "Cartagena de Indias", "Santa Marta")

    respuesta = client.get(f"/api/destinos/{cartagena['_id']}")

    assert respuesta.status_code == 200
    destino = respuesta.json()
    assert destino["id"] == str(cartagena["_id"])
    assert destino["nombre"] == "Cartagena de Indias"
    assert set(destino) == CAMPOS_DEL_MODELO


def test_detalle_inexistente_responde_404(client, db):
    respuesta = client.get(f"/api/destinos/{ObjectId()}")

    assert respuesta.status_code == 404
    assert respuesta.json()["error"] == "recurso_no_encontrado"


def test_detalle_con_id_invalido_responde_422(client, db):
    respuesta = client.get("/api/destinos/no-es-un-id")

    assert respuesta.status_code == 422
    assert respuesta.json()["error"] == "identificador_invalido"


def test_sin_base_de_datos_responde_503(client):
    # Sin el fixture db, get_database() no tiene conexión.
    respuesta = client.get("/api/destinos")

    assert respuesta.status_code == 503
    assert respuesta.json()["error"] == "base_de_datos_no_disponible"
