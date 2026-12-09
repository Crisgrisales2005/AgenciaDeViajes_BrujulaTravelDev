from bson import ObjectId

from app.config import settings
from app.repository.chunks import ChunkRepository
from tests.conftest import correr, insertar


def test_busqueda_local_ordena_por_coseno_y_respeta_filtros(db, monkeypatch):
    monkeypatch.setattr(settings, "vector_search_local", True)
    guia_id = ObjectId()
    insertar(
        db,
        "chunks",
        doc_id=guia_id,
        chunk_index=0,
        estrategia_chunking="sentence-aware",
        chunk_texto="Cartagena",
        embedding=[1.0, 0.0],
        metadatos={"idioma": "es", "destino_nombre": "Cartagena"},
    )
    insertar(
        db,
        "chunks",
        doc_id=ObjectId(),
        chunk_index=0,
        estrategia_chunking="sentence-aware",
        chunk_texto="Playa",
        embedding=[0.0, 1.0],
        metadatos={"idioma": "es", "destino_nombre": "Santa Marta"},
    )
    insertar(
        db,
        "chunks",
        doc_id=ObjectId(),
        chunk_index=0,
        estrategia_chunking="sentence-aware",
        chunk_texto="English",
        embedding=[1.0, 0.0],
        metadatos={"idioma": "en"},
    )

    resultados = correr(
        ChunkRepository.buscar_similares([1.0, 0.0], 5, {"metadatos.idioma": "es"})
    )

    assert [resultado["texto"] for resultado in resultados] == ["Cartagena", "Playa"]
    assert resultados[0]["puntaje"] == 1.0
    assert resultados[1]["puntaje"] == 0.5
    assert resultados[0]["metadatos"]["doc_id"] == guia_id
