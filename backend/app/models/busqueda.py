from datetime import date
from typing import Literal

from pydantic import BaseModel


class FiltrosBusqueda(BaseModel):
    idioma: str | None = None
    fecha_desde: date | None = None
    fecha_hasta: date | None = None
    etiquetas: list[str] | None = None
    destino_id: str | None = None
    estrategia: str | None = None


class ConsultaBusqueda(BaseModel):
    consulta: str
    modo: Literal["semantico", "texto", "imagen"]
    limite: int = 5
    filtros: FiltrosBusqueda | None = None


class MetadatosResultado(BaseModel):
    idioma: str | None = None
    fecha: date | None = None
    etiquetas: list[str] | None = None
    destino_id: str | None = None
    destino_nombre: str | None = None
    estrategia_chunking: str | None = None
    doc_id: str | None = None


class ResultadoBusqueda(BaseModel):
    puntaje: float
    texto: str | None = None
    metadatos: MetadatosResultado | None = None
    url: str | None = None
    miniatura: str | None = None
    pie: str | None = None


class RespuestaBusqueda(BaseModel):
    resultados: list[ResultadoBusqueda]
