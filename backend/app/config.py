from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    """Lee la configuración desde las variables de entorno y desde backend/.env."""

    mongo_uri: str = ""
    mongo_db_name: str = ""
    app_host: str = "0.0.0.0"
    app_port: int = 3000
    app_env: str = "development"
    cors_origins: str = ""
    embedding_model: str = "all-MiniLM-L6-v2"
    embedding_dimensions: int = 384
    embedding_image_dimensions: int = 512
    embedding_image_model: str = "clip-ViT-B-32"
    # Codificador de texto que acompaña a CLIP en texto → imagen. Igual a embedding_image_model lo apaga.
    embedding_image_text_model: str = "clip-ViT-B-32-multilingual-v1"
    chunk_size: int = 256
    chunk_overlap: int = 50
    sentence_max: int = 5
    sentence_overlap: int = 1
    max_tokens_chunk: int = 512
    vector_similarity: str = "cosine"
    vector_index_chunks: str = "vector_chunks"
    vector_index_imagenes: str = "vector_imagenes"
    vector_search_local: bool = False
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-20b"
    rag_umbral: float = 0.76
    rag_contexto: int = 4
    # Evaluación de chunking: las dos estrategias acertaron 10/10. En el empate se queda sentence-aware.
    rag_estrategia: str = "sentence-aware"

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("app_host", mode="before")
    @classmethod
    def host_por_defecto(cls, value: str | None) -> str:
        if value is None or str(value).strip() == "":
            return "0.0.0.0"
        return str(value).strip()

    @field_validator("app_port", mode="before")
    @classmethod
    def puerto_por_defecto(cls, value: str | int | None) -> int:
        if value is None or str(value).strip() == "":
            return 3000
        return int(value)

    @field_validator("app_env", mode="before")
    @classmethod
    def entorno_por_defecto(cls, value: str | None) -> str:
        if value is None or str(value).strip() == "":
            return "development"
        return str(value).strip()

    @field_validator(
        "embedding_model",
        "embedding_image_model",
        "embedding_image_text_model",
        "groq_model",
        mode="before",
    )
    @classmethod
    def modelo_por_defecto(cls, value: str | None, info) -> str:
        defectos = {
            "embedding_model": "all-MiniLM-L6-v2",
            "embedding_image_model": "clip-ViT-B-32",
            "embedding_image_text_model": "clip-ViT-B-32-multilingual-v1",
            "groq_model": "openai/gpt-oss-20b",
        }
        if value is None or str(value).strip() == "":
            return defectos[info.field_name]
        return str(value).strip()

    @field_validator("embedding_dimensions", mode="before")
    @classmethod
    def dimensiones_por_defecto(cls, value: str | int | None) -> int:
        if value is None or str(value).strip() == "":
            return 384
        return int(value)

    @field_validator(
        "embedding_image_dimensions",
        "chunk_size",
        "chunk_overlap",
        "sentence_max",
        "sentence_overlap",
        "max_tokens_chunk",
        "rag_contexto",
        mode="before",
    )
    @classmethod
    def entero_por_defecto(cls, value: str | int | None, info) -> int:
        defectos = {
            "embedding_image_dimensions": 512,
            "chunk_size": 256,
            "chunk_overlap": 50,
            "sentence_max": 5,
            "sentence_overlap": 1,
            "max_tokens_chunk": 512,
            "rag_contexto": 4,
        }
        if value is None or str(value).strip() == "":
            return defectos[info.field_name]
        return int(value)

    @field_validator("vector_similarity", "vector_index_chunks", "vector_index_imagenes", mode="before")
    @classmethod
    def texto_por_defecto(cls, value: str | None, info) -> str:
        defectos = {
            "vector_similarity": "cosine",
            "vector_index_chunks": "vector_chunks",
            "vector_index_imagenes": "vector_imagenes",
        }
        if value is None or str(value).strip() == "":
            return defectos[info.field_name]
        return str(value).strip()

    @field_validator("rag_estrategia", mode="before")
    @classmethod
    def estrategia_por_defecto(cls, value: str | None) -> str:
        # Vacío usa la ganadora. La corrida empató 10/10, así que se queda sentence-aware.
        if value is None or str(value).strip() == "":
            return "sentence-aware"
        texto = str(value).strip()
        if texto not in ("fixed-size", "sentence-aware"):
            return "sentence-aware"
        return texto

    @field_validator("rag_umbral", mode="before")
    @classmethod
    def umbral_por_defecto(cls, value: str | float | None) -> float:
        # Entre el mejor puntaje ajeno (0.71, cambiar un neumático) y el del tema (0.82, centro amurallado).
        if value is None or str(value).strip() == "":
            return 0.76
        return float(value)

    @property
    def mongo_configurado(self) -> bool:
        return bool(self.mongo_uri.strip() and self.mongo_db_name.strip())

    @property
    def origenes_cors(self) -> list[str]:
        if not self.cors_origins.strip():
            return ["http://localhost:5173", "http://127.0.0.1:5173"]
        return [origen.strip() for origen in self.cors_origins.split(",") if origen.strip()]


settings = Settings()
