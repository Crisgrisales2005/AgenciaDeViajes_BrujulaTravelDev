"""HU-DAT-002: corpus de guías (Wikivoyage) e imágenes (Commons). Sin red: usa los archivos versionados."""

import re
from datetime import date

import mongomock
import pytest
from bson import ObjectId

from app.auditar_referencias import auditar
from app.cargar_corpus import cargar_corpus, leer_corpus
from app.cargar_datos import cargar, oid_fijo
from app.datos_semilla import DESTINOS
from app.descargar_corpus import LICENCIA_LIBRE, licencia_corta, nombre_corto, secciones

GUIAS, IMAGENES = leer_corpus()
NOMBRES_DESTINOS = {d["nombre"] for d in DESTINOS}


# ───────────── Partes puras de la descarga ─────────────


def test_parte_el_articulo_en_secciones_utiles():
    relleno = " ".join(["palabra"] * 90)
    extracto = (
        f"Intro corta.\n\n== Understand ==\n{relleno}\n=== Climate ===\nHace calor. {relleno}\n"
        f"== Connect ==\n{relleno}\n== See ==\nPoco.\n== Eat ==\n{relleno}\n== Eat ==\nMás comida."
    )

    resultado = secciones(extracto, "en")

    assert [(encabezado, etiqueta) for encabezado, etiqueta, _ in resultado] == [
        ("Understand", "historia"),  # Connect no es una sección de guía; See y la intro son muy cortas
        ("Eat", "gastronomia"),
    ]
    assert "Climate:\nHace calor." in resultado[0][2]  # el subtítulo queda como línea
    assert resultado[1][2].endswith("Más comida.")  # un encabezado repetido se une


def test_acepta_secciones_escritas_con_un_solo_igual():
    relleno = " ".join(["palabra"] * 90)
    extracto = f"\n= Entender =\nPoco.\n= Entrar =\n{relleno}\n= Ver =\n{relleno}\n=== Museo ===\nAbre a diario."

    resultado = secciones(extracto, "es")  # así viene es:Ipiales

    assert [(encabezado, etiqueta) for encabezado, etiqueta, _ in resultado] == [
        ("Entrar", "transporte"),
        ("Ver", "atracciones"),
    ]
    assert "Museo:\nAbre a diario." in resultado[1][2]  # el subtítulo no se confunde con una sección


def test_nombres_y_licencias_cortos():
    assert nombre_corto("Cartagena (Colombia)") == "Cartagena"
    assert licencia_corta("https://creativecommons.org/licenses/by-sa/4.0/", "x") == "CC BY-SA 4.0"
    assert LICENCIA_LIBRE.match("CC0") and LICENCIA_LIBRE.match("Public domain")
    assert not LICENCIA_LIBRE.match("Fair use")


# ───────────── El corpus versionado cumple la HU ─────────────


def test_al_menos_100_guias_en_mas_de_un_idioma():
    assert len(GUIAS) >= 100
    assert {g["idioma"] for g in GUIAS} >= {"es", "en"}
    assert len({g["clave"] for g in GUIAS}) == len(GUIAS)


def test_cada_guia_tiene_un_destino_un_idioma_etiquetas_fecha_y_fuente():
    for guia in GUIAS:
        assert guia["destino"] in NOMBRES_DESTINOS
        assert re.fullmatch(r"[a-z]{2}", guia["idioma"])
        assert guia["etiquetas"] and len(set(guia["etiquetas"])) == len(guia["etiquetas"])
        assert date.fromisoformat(guia["fecha"])
        assert len(guia["contenido"].split()) >= 80
        fuente = guia["fuente"]
        assert fuente["nombre"].startswith("Wikivoyage") and fuente["url"].startswith("https://")
        assert fuente["licencia"].startswith("CC BY-SA")  # se respeta: atribución y misma licencia


def test_al_menos_50_imagenes_con_url_miniatura_pie_autor_y_licencia_libre():
    assert len(IMAGENES) >= 50
    assert len({i["archivo"] for i in IMAGENES}) == len(IMAGENES)
    for imagen in IMAGENES:
        assert imagen["url"].startswith("https://") and imagen["miniatura_url"].startswith("https://")
        assert imagen["pie"] and imagen["autor"] and LICENCIA_LIBRE.match(imagen["licencia"])
        assert imagen["destino"] in NOMBRES_DESTINOS


# ───────────── Carga en MongoDB ─────────────


@pytest.fixture
def base():
    db = mongomock.MongoClient()["brujula_corpus"]
    cargar(db)  # los destinos de la semilla
    return db


def test_carga_guias_con_fuente_e_imagenes_pendientes(base):
    resumen = cargar_corpus(base, GUIAS, IMAGENES)

    assert resumen["guias"] == base["guias"].count_documents({"fuente": {"$exists": True}}) == len(GUIAS)
    assert base["chunk_imagenes"].count_documents({"estado": "pendiente"}) == len(IMAGENES)
    imagen = base["chunk_imagenes"].find_one({"pie": "Plaza Botero"})
    assert imagen["miniatura_url"].endswith(".jpg") and imagen["autor"] and imagen["licencia"]
    guia = base["guias"].find_one({"_id": imagen["guia_id"]})
    assert guia["destino_nombre"] == "Medellín"


def test_una_imagen_se_asocia_a_varias_guias_que_copian_la_miniatura(base):
    cargar_corpus(base, GUIAS, IMAGENES)
    imagen = base["chunk_imagenes"].find_one({"pie": "Plaza Botero"})

    con_la_imagen = list(base["guias"].find({"imagenes.imagen_id": imagen["_id"]}))

    assert {g["idioma"] for g in con_la_imagen} == {"es", "en"}
    copia = next(i for i in con_la_imagen[0]["imagenes"] if i["imagen_id"] == imagen["_id"])
    assert copia["miniatura_url"] == imagen["miniatura_url"] and copia["autor"] == imagen["autor"]


def test_cargar_dos_veces_no_duplica_ni_reinicia_las_imagenes_procesadas(base):
    cargar_corpus(base, GUIAS, IMAGENES)
    procesada = base["chunk_imagenes"].find_one({"pie": "Plaza Botero"})
    base["chunk_imagenes"].update_one({"_id": procesada["_id"]},
                                      {"$set": {"estado": "procesada", "embedding": [0.1] * 512, "modelo": "clip"}})

    segunda = cargar_corpus(base, GUIAS, IMAGENES)

    assert segunda["imagenes_nuevas"] == 0
    assert base["guias"].count_documents({}) == len(GUIAS)
    assert base["chunk_imagenes"].count_documents({}) == len(IMAGENES)
    assert base["chunk_imagenes"].find_one({"_id": procesada["_id"]})["estado"] == "procesada"


def test_si_cambia_la_url_la_imagen_vuelve_a_pendiente(base):
    cargar_corpus(base, GUIAS, IMAGENES)
    archivo = IMAGENES[0]["archivo"]
    imagen_id = oid_fijo(f"chunk_imagenes:{archivo}")
    base["chunk_imagenes"].update_one({"_id": imagen_id}, {"$set": {"estado": "procesada", "embedding": [0.1], "modelo": "c"}})
    cambiadas = [{**IMAGENES[0], "url": "https://upload.wikimedia.org/otra.jpg"}, *IMAGENES[1:]]

    cargar_corpus(base, GUIAS, cambiadas)

    imagen = base["chunk_imagenes"].find_one({"_id": imagen_id})
    assert imagen["estado"] == "pendiente" and "embedding" not in imagen


def test_no_toca_otras_guias_ni_deja_referencias_rotas(base):
    destino = base["destinos"].find_one({"nombre": "Cali"})
    propia = base["guias"].insert_one({"titulo": "Salsa de noche en Cali", "idioma": "es", "contenido": "Texto.",
                                       "destino_id": destino["_id"], "destino_nombre": "Cali", "imagenes": []}).inserted_id

    cargar_corpus(base, GUIAS, IMAGENES)

    assert base["guias"].find_one({"_id": propia})["titulo"] == "Salsa de noche en Cali"
    assert all(documentos == [] for documentos in auditar(base).values())


def test_sin_los_destinos_cargados_avisa(base):
    base["destinos"].delete_many({"nombre": "Leticia"})

    with pytest.raises(ValueError, match="Leticia"):
        cargar_corpus(base, GUIAS, IMAGENES)


# ───────────── API de guías ─────────────


def test_api_filtra_guias_con_fotos_y_muestra_fuente_y_credito(client, db):
    cargar(db.delegate)
    cargar_corpus(db.delegate, GUIAS, IMAGENES)

    con_fotos = client.get("/api/guias", params={"con_imagenes": True, "limit": 100}).json()
    detalle = client.get(f"/api/guias/{con_fotos[0]['id']}").json()

    assert con_fotos and all(guia["imagenes"] for guia in con_fotos)
    assert len(con_fotos) < len(GUIAS)
    assert {"autor", "licencia"} <= set(con_fotos[0]["imagenes"][0])
    assert detalle["fuente"]["licencia"] == "CC BY-SA 4.0" and detalle["fuente"]["url"].startswith("https://")
    assert client.get("/api/guias", params={"limit": 101}).status_code == 422
    assert ObjectId.is_valid(detalle["id"])
