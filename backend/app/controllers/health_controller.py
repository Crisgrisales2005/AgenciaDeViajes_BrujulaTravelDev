from fastapi import APIRouter

from app.config import settings
from app.database import ping_database
from app.models.health import Health

router = APIRouter(tags=["salud"])


@router.get("/health", response_model=Health)
async def health() -> Health:
    """Indica si la API está en marcha y si MongoDB responde."""
    try:
        conectada = await ping_database()
    except Exception:
        conectada = False

    return Health(
        status="ok",
        entorno=settings.app_env,
        base_de_datos="conectada" if conectada else "desconectada",
    )
