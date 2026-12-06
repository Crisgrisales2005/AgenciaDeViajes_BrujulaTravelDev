from fastapi import APIRouter, Query

from app.models.incidente import Incidente, SolucionDeAgente
from app.services import incidentes

router = APIRouter(prefix="/api", tags=["incidentes"])

SKIP = Query(0, ge=0, description="Cuántos saltar.")
LIMIT = Query(20, ge=1, le=50, description="Cuántos devolver (máximo 50).")


# exclude_none: un incidente abierto no trae el campo solucion (ni null).
@router.get("/usuarios/{usuario_id}/incidentes", response_model=list[Incidente], response_model_exclude_none=True)
async def incidentes_de_usuario(usuario_id: str, skip: int = SKIP, limit: int = LIMIT) -> list[Incidente]:
    """Incidentes del usuario, del más reciente al más antiguo. 404 si el usuario no existe."""
    return await incidentes.de_usuario(usuario_id, skip, limit)


@router.get(
    "/agentes/{agente_id}/soluciones", response_model=list[SolucionDeAgente], response_model_exclude_none=True
)
async def soluciones_de_agente(
    agente_id: str,
    skip: int = SKIP,
    limit: int = LIMIT,
    incluir_agente: bool = Query(False, description="Agrega agente_nombre (una lectura más a agentes)."),
) -> list[SolucionDeAgente]:
    """Incidentes que resolvió el agente, por fecha de solución descendente. 404 si el agente no existe."""
    return await incidentes.soluciones_de_agente(agente_id, skip, limit, incluir_agente)
