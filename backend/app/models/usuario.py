from pydantic import BaseModel


class EntradaHistorial(BaseModel):
    consulta: str
    respuesta: str
    fecha: str
