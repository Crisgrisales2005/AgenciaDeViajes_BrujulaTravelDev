from fastapi import APIRouter, Query

from app.models.destino import Destino
from app.services.destinos import listar, obtener

router = APIRouter(prefix="/api", tags=["destinos"])


@router.get("/destinos", response_model=list[Destino])
async def listar_destinos(
    skip: int = Query(0, ge=0, description="Cuántos destinos saltar."),
    limit: int = Query(100, ge=1, le=100, description="Cuántos destinos devolver (máximo 100)."),
) -> list[Destino]:
    """Devuelve los destinos ordenados por nombre, como arreglo (lo que espera la interfaz)."""
    return await listar(skip=skip, limit=limit)


@router.get("/destinos/{destino_id}", response_model=Destino)
async def obtener_destino(destino_id: str) -> Destino:
    """Devuelve un destino por su id: 404 si no existe, 422 si el id no es válido."""
    return await obtener(destino_id)
