"""Controladores: rutas HTTP. El grupo registra aquí cada recurso nuevo."""

from app.controllers.busqueda_controller import router as busqueda_router
from app.controllers.destino_controller import router as destino_router
from app.controllers.guia_controller import router as guia_router
from app.controllers.health_controller import router as health_router
from app.controllers.rag_controller import router as rag_router
from app.controllers.usuario_controller import router as usuario_router

__all__ = [
    "busqueda_router",
    "destino_router",
    "guia_router",
    "health_router",
    "rag_router",
    "usuario_router",
]
