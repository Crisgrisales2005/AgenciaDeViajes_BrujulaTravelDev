from typing import Literal

from pydantic import BaseModel, Field

Prioridad = Literal["baja", "media", "alta", "critica"]
EstadoIncidente = Literal["abierto", "resuelto"]


class Solucion(BaseModel):
    agente_id: str
    descripcion: str
    fecha: str = Field(description="YYYY-MM-DD")


class Incidente(BaseModel):
    id: str
    reserva_id: str
    tipo: str
    descripcion: str
    prioridad: Prioridad
    estado: EstadoIncidente
    fecha_reporte: str = Field(description="YYYY-MM-DD")
    solucion: Solucion | None = Field(default=None, description="Solo si está resuelto; un incidente abierto no la trae.")


class SolucionDeAgente(BaseModel):
    """Un incidente resuelto visto desde el agente que lo resolvió."""

    incidente_id: str
    reserva_id: str
    tipo: str
    prioridad: Prioridad
    fecha_reporte: str = Field(description="YYYY-MM-DD")
    fecha_solucion: str = Field(description="YYYY-MM-DD")
    solucion: str = Field(description="Texto de la solución.")
    agente_nombre: str | None = Field(default=None, description="Solo con incluir_agente=true.")
