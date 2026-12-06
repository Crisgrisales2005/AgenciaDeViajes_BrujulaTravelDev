from pydantic import BaseModel, Field


class VentasAgente(BaseModel):
    agente_id: str
    codigo: str
    nombre: str
    numero_reservas: int = Field(description="Reservas que cuentan como venta en el rango.")
    total_vendido: int | float


class DestinoTop(BaseModel):
    destino_id: str
    nombre: str
    calificacion_promedio: float = Field(description="Un decimal, entre 1 y 5.")
    total_resenas: int
