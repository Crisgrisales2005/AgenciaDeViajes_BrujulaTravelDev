"""Controladores: rutas HTTP. El grupo registra aquí cada recurso nuevo."""

from app.controllers.health_controller import router as health_router

__all__ = ["health_router"]
