from typing import Any

from pydantic import BaseModel, ConfigDict


class ConsultaRag(BaseModel):
    model_config = ConfigDict(extra="forbid")

    pregunta: str
    filtros: dict[str, Any] | None = None
    usuario_id: str | None = None


class Fuente(BaseModel):
    guia: str
    destino: str
    fragmento: str


class RespuestaRag(BaseModel):
    respuesta: str
    fuentes: list[Fuente]
