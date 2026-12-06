"""Repositorios: acceso a MongoDB. Cada colección hereda de BaseRepository."""

from app.repository.agentes import AgenteRepository
from app.repository.base import BaseRepository
from app.repository.chunks import ChunkRepository
from app.repository.destinos import DestinoRepository
from app.repository.guias import GuiaRepository
from app.repository.imagenes import ImagenRepository
from app.repository.incidentes import IncidenteRepository
from app.repository.paquetes import PaqueteRepository
from app.repository.resenas import ResenaRepository
from app.repository.reservas import ReservaRepository
from app.repository.usuarios import UsuarioRepository

__all__ = [
    "AgenteRepository",
    "BaseRepository",
    "ChunkRepository",
    "DestinoRepository",
    "GuiaRepository",
    "ImagenRepository",
    "IncidenteRepository",
    "PaqueteRepository",
    "ResenaRepository",
    "ReservaRepository",
    "UsuarioRepository",
]
