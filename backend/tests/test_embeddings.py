"""Modelos de búsqueda: mezcla de codificadores en texto → imagen, precarga y carga desde la caché.

Ninguna prueba descarga un modelo ni importa PyTorch.
"""

import sys
import threading
from io import BytesIO
from types import SimpleNamespace

import numpy as np
import pytest
from PIL import Image

from app.config import settings
from app.models.busqueda import ConsultaBusqueda
from app.models.rag import ConsultaRag
from app.repository.chunks import ChunkRepository
from app.repository.guias import GuiaRepository
from app.repository.imagenes import ImagenRepository
from app.services import embeddings
from app.services.busqueda import buscar
from app.services.embeddings import IncrustadorCLIP, IncrustadorMiniLM, precargar
from app.services.rag import SIN_INFORMACION_ES, responder
from tests.conftest import correr


class _Modelo:
    def __init__(self, vector: list[float]) -> None:
        self.vector = np.array([vector], dtype=np.float32)
        self.entradas: list = []

    def encode(self, entradas, **_):
        self.entradas.append(entradas[0])
        return self.vector


@pytest.fixture
def modelos(monkeypatch: pytest.MonkeyPatch):
    """CLIP apunta al eje 0 y el multilingüe al eje 1, con normas distintas."""
    clip = _Modelo([3.0, 0.0])
    multilingue = _Modelo([0.0, 5.0])
    monkeypatch.setattr(IncrustadorCLIP, "_compartido", clip)
    monkeypatch.setattr(IncrustadorCLIP, "_compartido_nombre", "clip")
    monkeypatch.setattr(IncrustadorCLIP, "_texto_compartido", multilingue)
    monkeypatch.setattr(IncrustadorCLIP, "_texto_compartido_nombre", "multilingue")
    return clip, multilingue


def test_el_texto_promedia_los_dos_codificadores_con_el_mismo_peso(modelos):
    clip, multilingue = modelos

    vector = IncrustadorCLIP("clip", 2, "multilingue").incrustar_texto("playa")

    # Cada vector se lleva a norma 1 antes de promediar: el de norma 5 no pesa más que el de 3.
    assert vector == [0.5, 0.5]
    assert clip.entradas == ["playa"]
    assert multilingue.entradas == ["playa"]


def test_con_el_mismo_modelo_de_texto_solo_se_usa_clip(modelos):
    _, multilingue = modelos

    vector = IncrustadorCLIP("clip", 2, "clip").incrustar_texto("playa")

    assert vector == [3.0, 0.0]
    assert multilingue.entradas == []


def test_la_imagen_no_pasa_por_el_codificador_de_texto(modelos):
    _, multilingue = modelos
    foto = BytesIO()
    Image.new("RGB", (4, 4), "blue").save(foto, format="PNG")

    vector = IncrustadorCLIP("clip", 2, "multilingue").incrustar_imagen(foto.getvalue())

    assert vector == [3.0, 0.0]
    assert multilingue.entradas == []


def test_rechaza_un_vector_de_otro_tamano(modelos):
    with pytest.raises(ValueError, match="512 dimensiones"):
        IncrustadorCLIP("clip", 512, "multilingue").incrustar_texto("playa")


def test_el_modo_imagen_busca_con_el_vector_mezclado(modelos, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(settings, "embedding_image_model", "clip")
    monkeypatch.setattr(settings, "embedding_image_text_model", "multilingue")
    monkeypatch.setattr(settings, "embedding_image_dimensions", 2)
    recibido = {}

    async def similares(vector, limite):
        recibido.update(vector=vector, limite=limite)
        return [
            {"_id": 1, "puntaje": 0.61, "url": "https://ejemplo.org/letrero.jpg", "pie": "Letrero"},
            {"_id": 2, "puntaje": 0.64, "url": "https://ejemplo.org/playa.jpg", "pie": "Playa"},
        ]

    async def miniaturas(_):
        return {}

    monkeypatch.setattr(ImagenRepository, "buscar_similares", similares)
    monkeypatch.setattr(GuiaRepository, "miniaturas_de", miniaturas)

    respuesta = correr(buscar(ConsultaBusqueda(consulta="playas del caribe", modo="imagen", limite=2)))

    assert recibido == {"vector": [0.5, 0.5], "limite": 2}
    assert [resultado.pie for resultado in respuesta.resultados] == ["Playa", "Letrero"]


class _Incrustador:
    def __init__(self) -> None:
        self.hilos: list[threading.Thread] = []

    def incrustar(self, textos: list[str]) -> list[list[float]]:
        self.hilos.append(threading.current_thread())
        return [[0.1, 0.2]]


@pytest.fixture
def sin_fragmentos(monkeypatch: pytest.MonkeyPatch) -> list:
    vectores: list = []

    async def similares(vector, limite, filtro):
        vectores.append(vector)
        return []

    monkeypatch.setattr(ChunkRepository, "buscar_similares", similares)
    return vectores


def test_la_busqueda_semantica_calcula_el_vector_fuera_del_bucle_de_la_api(sin_fragmentos):
    incrustador = _Incrustador()

    respuesta = correr(buscar(ConsultaBusqueda(consulta="playa", modo="semantico"), incrustador))

    assert respuesta.resultados == []
    assert sin_fragmentos == [[0.1, 0.2]]
    assert incrustador.hilos[0] is not threading.current_thread()


def test_el_asistente_calcula_el_vector_fuera_del_bucle_de_la_api(sin_fragmentos):
    incrustador = _Incrustador()

    respuesta = correr(responder(ConsultaRag(pregunta="¿Cómo cambio un neumático?"), incrustador))

    assert respuesta.respuesta == SIN_INFORMACION_ES
    assert sin_fragmentos == [[0.1, 0.2]]
    assert incrustador.hilos[0] is not threading.current_thread()


def _libreria_falsa(monkeypatch: pytest.MonkeyPatch, en_cache: bool) -> list[dict]:
    """Reemplaza sentence_transformers: la prueba no importa PyTorch ni toca la red."""
    opciones_vistas: list[dict] = []

    def fabrica(nombre, **opciones):
        opciones_vistas.append(opciones)
        if opciones.get("local_files_only") and not en_cache:
            raise OSError("el modelo no está en la caché")
        return f"modelo {nombre}"

    monkeypatch.setitem(sys.modules, "sentence_transformers", SimpleNamespace(SentenceTransformer=fabrica))
    return opciones_vistas


def test_abre_el_modelo_desde_la_cache_sin_consultar_a_hugging_face(monkeypatch: pytest.MonkeyPatch):
    opciones_vistas = _libreria_falsa(monkeypatch, en_cache=True)

    assert embeddings._abrir("clip") == "modelo clip"
    assert opciones_vistas == [{"local_files_only": True}]


def test_si_el_modelo_no_esta_en_la_cache_lo_descarga(monkeypatch: pytest.MonkeyPatch):
    opciones_vistas = _libreria_falsa(monkeypatch, en_cache=False)

    assert embeddings._abrir("clip") == "modelo clip"
    assert opciones_vistas == [{"local_files_only": True}, {}]


def test_la_precarga_sigue_aunque_un_modelo_falle(monkeypatch: pytest.MonkeyPatch, caplog):
    cargados = []

    def falla(self):
        raise OSError("sin conexión")

    monkeypatch.setattr(IncrustadorMiniLM, "_cargar", falla)
    monkeypatch.setattr(IncrustadorCLIP, "_cargar", lambda self: cargados.append("clip"))
    monkeypatch.setattr(IncrustadorCLIP, "_cargar_texto", lambda self: cargados.append("texto"))

    with caplog.at_level("WARNING", logger=embeddings.logger.name):
        precargar()

    assert cargados == ["clip", "texto"]
    assert "No se pudo precargar" in caplog.text
