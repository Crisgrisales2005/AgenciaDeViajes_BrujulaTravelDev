from fastapi import APIRouter, Query

from app.models.resena import Resena, ResenaNueva
from app.services import resenas

router = APIRouter(prefix="/api", tags=["resenas"])


@router.get("/destinos/{destino_id}/resenas", response_model=list[Resena])
async def resenas_de_destino(
    destino_id: str,
    skip: int = Query(0, ge=0, description="Cuántas reseñas saltar."),
    limit: int = Query(20, ge=1, le=50, description="Cuántas reseñas devolver (máximo 50)."),
) -> list[Resena]:
    """Reseñas de la más reciente a la más antigua. 404 si el destino no existe; [] si no tiene reseñas."""
    return await resenas.de_destino(destino_id, skip, limit)


@router.post("/resenas", response_model=Resena, status_code=201)
async def publicar_resena(datos: ResenaNueva) -> Resena:
    """Publica la reseña y actualiza el promedio del destino en una transacción. 404 dice qué falta."""
    return await resenas.publicar(datos)
