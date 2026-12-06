"""HU-CAT-002: detalle completo de un paquete."""

from bson import ObjectId


def _paquete(semilla, nombre: str) -> dict:
    return semilla["paquetes"].find_one({"nombre": nombre})


def test_devuelve_el_paquete_completo(client, semilla):
    original = _paquete(semilla, "Eje Cafetero y Medellín")

    respuesta = client.get(f"/api/paquetes/{original['_id']}")

    assert respuesta.status_code == 200
    paquete = respuesta.json()
    assert paquete["id"] == str(original["_id"]) and "_id" not in paquete
    for campo in ("nombre", "descripcion", "duracion", "precio", "cupos", "fecha_viaje"):
        assert campo in paquete
    assert paquete["fecha_viaje"] == "2027-04-09"
    assert [d["nombre"] for d in paquete["destinos"]] == ["Medellín", "Salento"]
    assert [h["nombre"] for h in paquete["hoteles"]] == ["Hotel Eterna Primavera", "Finca Hotel Valle de Cocora"]
    assert all(isinstance(d["destino_id"], str) for d in paquete["destinos"])


def test_itinerario_un_dia_por_duracion_con_actividades_por_hora(client, semilla):
    original = _paquete(semilla, "Cartagena Colonial")  # el día 1 está guardado desordenado

    paquete = client.get(f"/api/paquetes/{original['_id']}").json()

    assert len(paquete["itinerario"]) == paquete["duracion"] == 4
    assert [dia["dia"] for dia in paquete["itinerario"]] == [1, 2, 3, 4]
    for dia in paquete["itinerario"]:
        horas = [actividad["hora"] for actividad in dia["actividades"]]
        assert horas == sorted(horas)
    assert [a["hora"] for a in paquete["itinerario"][0]["actividades"]] == ["09:30", "15:00", "19:30"]


def test_cada_transporte_trae_tipo_origen_destino_y_proveedor(client, semilla):
    original = _paquete(semilla, "Caribe Natural: Santa Marta y Tayrona")

    transportes = client.get(f"/api/paquetes/{original['_id']}").json()["transportes"]

    assert transportes[1] == {
        "tipo": "terrestre",
        "lugar_origen": "Santa Marta",
        "lugar_destino": "Parque Tayrona",
        "proveedor_id": str(original["transportes"][1]["proveedor_id"]),
    }


def test_un_paquete_sin_cupos_se_muestra_con_cupos_en_cero(client, semilla):
    original = _paquete(semilla, "Bogotá Express")

    respuesta = client.get(f"/api/paquetes/{original['_id']}")

    assert respuesta.status_code == 200
    assert respuesta.json()["cupos"] == 0


def test_una_sola_lectura_sin_consultas_adicionales(client, semilla, db, monkeypatch):
    original = _paquete(semilla, "Cartagena Colonial")
    lecturas: list[str] = []

    class BaseEspia:
        def __getitem__(self, nombre):
            lecturas.append(nombre)
            return db[nombre]

    monkeypatch.setattr("app.repository.base.get_database", lambda: BaseEspia())

    assert client.get(f"/api/paquetes/{original['_id']}").status_code == 200
    assert lecturas == ["paquetes"]


def test_inexistente_404_e_invalido_422(client, semilla):
    no_existe = client.get(f"/api/paquetes/{ObjectId()}")
    invalido = client.get("/api/paquetes/xyz")

    assert no_existe.status_code == 404 and no_existe.json()["error"] == "recurso_no_encontrado"
    assert invalido.status_code == 422 and invalido.json()["error"] == "identificador_invalido"
