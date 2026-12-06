from pydantic import BaseModel


class DestinoGuia(BaseModel):
    id: str
    nombre: str


class ImagenGuia(BaseModel):
    id: str
    miniatura: str
    pie: str
    url: str | None = None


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
