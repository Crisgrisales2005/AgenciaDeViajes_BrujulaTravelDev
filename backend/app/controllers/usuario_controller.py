from fastapi import APIRouter

from app.models.usuario import EntradaHistorial
from app.services.usuarios import listar_historial

router = APIRouter(prefix="/api", tags=["usuarios"])


@router.get("/usuarios/{usuario_id}/historial", response_model=list[EntradaHistorial])
async def obtener_historial(usuario_id: str) -> list[EntradaHistorial]:
    """Devuelve las últimas consultas de ese usuario, de la más reciente a la más antigua."""
    return await listar_historial(usuario_id)
