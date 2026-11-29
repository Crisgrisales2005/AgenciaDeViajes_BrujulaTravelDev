from fastapi import APIRouter, File, UploadFile

from app.models.busqueda import ConsultaBusqueda, RespuestaBusqueda
from app.services.busqueda import buscar, buscar_por_imagen

router = APIRouter(prefix="/api", tags=["busqueda"])


@router.post("/search", response_model=RespuestaBusqueda, response_model_exclude_none=True)
async def search(cuerpo: ConsultaBusqueda) -> RespuestaBusqueda:
    """Busca fragmentos, guías por palabras o imágenes parecidas a un texto."""
    return await buscar(cuerpo)


@router.post("/search/imagen", response_model=RespuestaBusqueda, response_model_exclude_none=True)
async def search_imagen(archivo: UploadFile = File(...)) -> RespuestaBusqueda:
    """Busca imágenes parecidas a una foto subida. El archivo no se guarda."""
    return await buscar_por_imagen(await archivo.read())
