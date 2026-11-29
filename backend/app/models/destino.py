from pydantic import BaseModel, Field


class UbicacionDestino(BaseModel):
    pais: str
    region: str | None = None


class Destino(BaseModel):
    id: str
    nombre: str
    ciudad: str
    descripcion: str
    ubicacion: UbicacionDestino = Field(description="País y, si existe, región.")
