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

    @property
    def mongo_configurado(self) -> bool:
        return bool(self.mongo_uri.strip() and self.mongo_db_name.strip())

    @property
    def origenes_cors(self) -> list[str]:
        if not self.cors_origins.strip():
            return ["http://localhost:5173", "http://127.0.0.1:5173"]
        return [origen.strip() for origen in self.cors_origins.split(",") if origen.strip()]


settings = Settings()
