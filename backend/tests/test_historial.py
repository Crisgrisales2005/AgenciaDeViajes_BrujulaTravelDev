"""HU-GUI-002: historial de consultas del usuario."""

from datetime import datetime, timedelta

import pytest
from bson import ObjectId

from app.repository.usuarios import UsuarioRepository
from app.services.errors import RecursoNoEncontrado
from tests.conftest import correr, insertar, leer

INICIO = datetime(2026, 12, 1, 9, 0)


def _usuario(db, consultas: list[str] | None = None) -> dict:
    campos = {"nombre": "Cliente", "documento": str(ObjectId()), "fecha_registro": INICIO}
    if consultas is not None:
        campos["historial_consultas"] = [
            {"consulta": texto, "respuesta": f"Respuesta a {texto}", "fecha": INICIO + timedelta(hours=i)}
            for i, texto in enumerate(consultas)
        ]
    return insertar(db, "usuarios", **campos)


def test_devuelve_de_la_mas_reciente_a_la_mas_antigua(client, db):
    usuario = _usuario(db, ["primera", "segunda", "tercera"])

    respuesta = client.get(f"/api/usuarios/{usuario['_id']}/historial")

    assert respuesta.status_code == 200
    historial = respuesta.json()
    assert [entrada["consulta"] for entrada in historial] == ["tercera", "segunda", "primera"]
    assert historial[0] == {
        "consulta": "tercera",
        "respuesta": "Respuesta a tercera",
        "fecha": "2026-12-01T11:00:00",
    }


def test_usuario_sin_consultas_responde_200_y_lista_vacia(client, db):
    usuario = _usuario(db)

    respuesta = client.get(f"/api/usuarios/{usuario['_id']}/historial")

    assert respuesta.status_code == 200
    assert respuesta.json() == []


def test_usuario_inexistente_responde_404(client, db):
    respuesta = client.get(f"/api/usuarios/{ObjectId()}/historial")

    assert respuesta.status_code == 404
    assert respuesta.json()["error"] == "recurso_no_encontrado"


def test_id_invalido_responde_422(client, db):
    respuesta = client.get("/api/usuarios/123/historial")

    assert respuesta.status_code == 422
    assert respuesta.json()["error"] == "identificador_invalido"


def test_solo_devuelve_las_consultas_del_usuario_de_la_ruta(client, db):
    ana = _usuario(db, ["playas de Cartagena"])
    _usuario(db, ["museos de Bogotá"])

    historial = client.get(f"/api/usuarios/{ana['_id']}/historial").json()

    assert [entrada["consulta"] for entrada in historial] == ["playas de Cartagena"]


def test_conserva_solo_las_50_ultimas(db):
    usuario = _usuario(db)

    for numero in range(1, 52):
        correr(
            UsuarioRepository.agregar_historial(
                usuario["_id"], f"consulta {numero}", "respuesta", INICIO + timedelta(minutes=numero)
            )
        )

    consultas = [e["consulta"] for e in leer(db, "usuarios", usuario["_id"])["historial_consultas"]]
    assert len(consultas) == 50
    assert consultas[0] == "consulta 2"  # la 1 se eliminó al registrar la 51
    assert consultas[-1] == "consulta 51"


def test_la_escritura_es_un_solo_push_sin_leer_el_arreglo(db, monkeypatch):
    usuario = _usuario(db, ["anterior"])
    coleccion = db["usuarios"]
    operaciones: list = []

    class Espia:
        def __getattr__(self, nombre):
            operaciones.append(nombre)
            return getattr(coleccion, nombre)

        async def update_one(self, filtro, cambios, **opciones):
            operaciones.append(("update_one", cambios))
            return await coleccion.update_one(filtro, cambios, **opciones)

    monkeypatch.setattr(UsuarioRepository, "collection", classmethod(lambda cls: Espia()))
    fecha = INICIO + timedelta(days=1)

    correr(UsuarioRepository.agregar_historial(usuario["_id"], "nueva", "ok", fecha))

    assert operaciones == [
        (
            "update_one",
            {
                "$push": {
                    "historial_consultas": {
                        "$each": [{"consulta": "nueva", "respuesta": "ok", "fecha": fecha}],
                        "$slice": -50,
                    }
                }
            },
        )
    ]


def test_registrar_en_usuario_inexistente_avisa_que_no_existe(db):
    with pytest.raises(RecursoNoEncontrado):
        correr(UsuarioRepository.agregar_historial(ObjectId(), "x", "y", INICIO))
