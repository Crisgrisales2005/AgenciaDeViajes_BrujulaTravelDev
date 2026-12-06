"""Controladores: rutas HTTP. El grupo registra aquí cada recurso nuevo."""

from app.controllers.busqueda_controller import router as busqueda_router
from app.controllers.destino_controller import router as destino_router
from app.controllers.guia_controller import router as guia_router
from app.controllers.health_controller import router as health_router
from app.controllers.incidente_controller import router as incidente_router
from app.controllers.paquete_controller import router as paquete_router
from app.controllers.rag_controller import router as rag_router
from app.controllers.reporte_controller import router as reporte_router
from app.controllers.resena_controller import router as resena_router
from app.controllers.reserva_controller import router as reserva_router
from app.controllers.usuario_controller import router as usuario_router

__all__ = [
    "busqueda_router",
    "destino_router",
    "guia_router",
    "health_router",
    "incidente_router",
    "paquete_router",
    "rag_router",
    "reporte_router",
    "resena_router",
    "reserva_router",
    "usuario_router",
]
