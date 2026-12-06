from fastapi import APIRouter, Query

from app.models.guia import Guia, GuiaConFotos
from app.services.guias import listar, obtener

router = APIRouter(prefix="/api", tags=["guias"])


@router.get("/guias", response_model=list[GuiaConFotos], response_model_exclude_none=True)
async def listar_guias(
    skip: int = Query(0, ge=0, description="Cuántas guías saltar."),
    limit: int = Query(100, ge=1, le=100, description="Cuántas guías devolver (máximo 100)."),
    con_imagenes: bool = Query(False, description="Solo las guías que traen fotos."),
) -> list[GuiaConFotos]:
    """Devuelve cada guía con las fotos, el pie y el crédito que ya trae el documento."""
    return await listar(skip=skip, limit=limit, con_imagenes=con_imagenes)


@router.get("/guias/{guia_id}", response_model=Guia, response_model_exclude_none=True)
async def obtener_guia(guia_id: str) -> Guia:
    """Devuelve la guía con su destino y sus imágenes en una sola lectura."""
    return await obtener(guia_id)
