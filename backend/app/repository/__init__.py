"""Repositorios: acceso a MongoDB. Cada colección hereda de BaseRepository."""

from app.repository.base import BaseRepository
from app.repository.chunks import ChunkRepository
from app.repository.destinos import DestinoRepository
from app.repository.guias import GuiaRepository
from app.repository.imagenes import ImagenRepository
from app.repository.usuarios import UsuarioRepository

__all__ = [
    "BaseRepository",
    "ChunkRepository",
    "DestinoRepository",
    "GuiaRepository",
    "ImagenRepository",
    "UsuarioRepository",
]
