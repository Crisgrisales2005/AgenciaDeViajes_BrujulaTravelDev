"""Búsqueda texto → imagen: mezcla de codificadores y precarga. Ninguna prueba descarga un modelo."""

from io import BytesIO

import numpy as np
import pytest
from PIL import Image

from app.config import settings
from app.models.busqueda import ConsultaBusqueda
from app.repository.guias import GuiaRepository
from app.repository.imagenes import ImagenRepository
from app.services import embeddings
from app.services.busqueda import buscar
from app.services.embeddings import IncrustadorCLIP, IncrustadorMiniLM, precargar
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
