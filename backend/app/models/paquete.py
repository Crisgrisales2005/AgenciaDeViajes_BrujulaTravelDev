from pydantic import BaseModel, Field


class Actividad(BaseModel):
    hora: str = Field(description="HH:MM. Las actividades de cada día vienen ordenadas por hora.")
    nombre: str
    descripcion: str | None = None


class DiaItinerario(BaseModel):
    dia: int
    titulo: str
    actividades: list[Actividad]


class Transporte(BaseModel):
    tipo: str
    lugar_origen: str | None = None
    lugar_destino: str | None = None
    proveedor_id: str


class DestinoDelPaquete(BaseModel):
    destino_id: str
    nombre: str = Field(description="Copia del nombre del destino: no requiere otra consulta.")


class HotelDelPaquete(BaseModel):
    hotel_id: str
    nombre: str = Field(description="Copia del nombre del hotel: no requiere otra consulta.")


class Paquete(BaseModel):
    """El paquete completo, tal como vive en un solo documento de la colección paquetes."""

    id: str
    nombre: str
    descripcion: str | None = None
    duracion: int = Field(description="Días del viaje (1 a 7); el itinerario trae un elemento por día.")
    precio: int | float = Field(description="Precio por persona.")
    cupos: int = Field(description="Cupos disponibles; 0 si el paquete está lleno.")
    fecha_viaje: str
    destinos: list[DestinoDelPaquete]
    hoteles: list[HotelDelPaquete] = []
    itinerario: list[DiaItinerario]
    transportes: list[Transporte] = []
