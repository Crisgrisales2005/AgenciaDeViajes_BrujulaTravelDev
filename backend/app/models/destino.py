from pydantic import BaseModel, Field


class UbicacionDestino(BaseModel):
    pais: str
    region: str | None = None


class Destino(BaseModel):
    """Solo campos del modelo de datos (validador de la colección destinos)."""

    id: str
    nombre: str
    descripcion: str
    ubicacion: UbicacionDestino = Field(description="País y, si existe, región.")
    calificacion_promedio: float | None = Field(
        default=None, description="Promedio de las reseñas (0 a 5); no existe si no hay reseñas."
    )
    total_resenas: int | None = Field(default=None, description="Cantidad de reseñas publicadas.")
