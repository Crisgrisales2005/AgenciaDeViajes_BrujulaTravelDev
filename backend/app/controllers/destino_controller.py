from fastapi import APIRouter

from app.models.destino import Destino
from app.services.destinos import listar, obtener

router = APIRouter(prefix="/api", tags=["destinos"])


@router.get("/destinos", response_model=list[Destino])
async def listar_destinos() -> list[Destino]:
    """Devuelve los destinos para la pantalla de la interfaz."""
    return await listar()


@router.get("/destinos/{destino_id}", response_model=Destino)
async def obtener_destino(destino_id: str) -> Destino:
    """Devuelve un destino por su id."""
    return await obtener(destino_id)
