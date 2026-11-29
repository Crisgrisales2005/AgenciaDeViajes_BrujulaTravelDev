from fastapi import APIRouter

from app.models.guia import Guia, GuiaConFotos
from app.services.guias import listar, obtener

router = APIRouter(prefix="/api", tags=["guias"])


@router.get("/guias", response_model=list[GuiaConFotos], response_model_exclude_none=True)
async def listar_guias() -> list[GuiaConFotos]:
    """Devuelve cada guía con las fotos y el pie que ya trae el documento."""
    return await listar()


@router.get("/guias/{guia_id}", response_model=Guia, response_model_exclude_none=True)
async def obtener_guia(guia_id: str) -> Guia:
    """Devuelve la guía con su destino y sus imágenes en una sola lectura."""
    return await obtener(guia_id)
