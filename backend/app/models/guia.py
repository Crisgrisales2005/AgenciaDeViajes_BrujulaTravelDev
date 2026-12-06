from pydantic import BaseModel


class DestinoGuia(BaseModel):
    id: str
    nombre: str


class ImagenGuia(BaseModel):
    id: str
    miniatura: str
    pie: str
    url: str | None = None
    autor: str | None = None  # crédito que exige la licencia de la foto
    licencia: str | None = None


class FuenteGuia(BaseModel):
    """De dónde sale el texto y con qué licencia (HU-DAT-002)."""

    nombre: str
    url: str
    licencia: str
    autor: str | None = None


class GuiaConFotos(BaseModel):
    id: str
    titulo: str
    destino: DestinoGuia
    imagenes: list[ImagenGuia]


class Guia(BaseModel):
    id: str
    titulo: str
    idioma: str
    fecha: str
    contenido: str
    etiquetas: list[str]
    destino: DestinoGuia
    imagenes: list[ImagenGuia]
    fuente: FuenteGuia | None = None
