from typing import Annotated

from pydantic import BaseModel, Field

# strict: 4.5, "4" o true no se convierten a entero; responden 422.
Calificacion = Annotated[int, Field(strict=True, ge=1, le=5, description="Entero de 1 a 5.")]


class Resena(BaseModel):
    id: str
    usuario_id: str
    destino_id: str
    calificacion: int = Field(description="Entero de 1 a 5.")
    comentario: str | None = None
    fecha: str = Field(description="YYYY-MM-DD; la asigna el servidor al publicar.")


class ResenaNueva(BaseModel):
    usuario_id: str
    destino_id: str
    calificacion: Calificacion
    comentario: str | None = Field(default=None, max_length=2000, description="Opcional, máximo 2000 caracteres.")
