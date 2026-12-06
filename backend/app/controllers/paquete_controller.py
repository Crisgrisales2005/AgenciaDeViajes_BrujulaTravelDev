from fastapi import APIRouter

from app.models.paquete import Paquete
from app.services.paquetes import obtener

router = APIRouter(prefix="/api", tags=["paquetes"])


@router.get("/paquetes/{paquete_id}", response_model=Paquete)
async def obtener_paquete(paquete_id: str) -> Paquete:
    """Paquete completo en una sola lectura: itinerario por día, transportes, destinos y hoteles."""
    return await obtener(paquete_id)
