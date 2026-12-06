from datetime import date

from fastapi import APIRouter, Query

from app.models.reporte import DestinoTop, VentasAgente
from app.services import reportes

router = APIRouter(prefix="/api/reportes", tags=["reportes"])


@router.get("/ventas", response_model=list[VentasAgente])
async def reporte_ventas(
    desde: date | None = Query(None, description="YYYY-MM-DD, incluido. Filtra por fecha de la reserva."),
    hasta: date | None = Query(None, description="YYYY-MM-DD, incluido."),
) -> list[VentasAgente]:
    """Ventas por agente, de mayor a menor total. Cuentan confirmada, pagada y completada; un agente
    sin ventas aparece con 0. Se calcula con una agregación en MongoDB."""
    return await reportes.ventas(desde, hasta)


@router.get("/destinos-top", response_model=list[DestinoTop])
async def destinos_mejor_calificados(
    limit: int = Query(10, ge=1, le=50, description="Cuántos destinos devolver (máximo 50)."),
) -> list[DestinoTop]:
    """Destinos con al menos una reseña, por calificación y luego por número de reseñas."""
    return await reportes.destinos_top(limit)
