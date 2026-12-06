"""Reseñas: lectura por destino (HU-RES-001) y publicación (HU-RES-006)."""

from datetime import UTC, datetime
from typing import Any

from bson import ObjectId

from app.models.resena import Resena, ResenaNueva
from app.repository.base import BaseRepository, documento_publico
from app.repository.destinos import DestinoRepository
from app.repository.resenas import ResenaRepository
from app.repository.usuarios import UsuarioRepository
from app.services.errors import RecursoNoEncontrado


async def de_destino(destino_id: str, skip: int, limit: int) -> list[Resena]:
    destino_oid = DestinoRepository._id_valido(destino_id)
    if not await DestinoRepository.existe(destino_oid):
        raise RecursoNoEncontrado("No existe ese destino.")
    documentos = await ResenaRepository.de_destino(destino_oid, skip=skip, limit=limit)
    return [Resena.model_validate(documento) for documento in documentos]


async def publicar(datos: ResenaNueva) -> Resena:
    usuario_oid = BaseRepository._id_valido(datos.usuario_id)
    destino_oid = BaseRepository._id_valido(datos.destino_id)
    documento: dict[str, Any] = {
        "usuario_id": usuario_oid,
        "destino_id": destino_oid,
        "fecha": datetime.now(UTC).replace(tzinfo=None),  # la asigna el servidor, en UTC
        "calificacion": datos.calificacion,
    }
    comentario = (datos.comentario or "").strip()
    if comentario:
        documento["comentario"] = comentario

    async def operacion(sesion: Any) -> ObjectId:
        if not await UsuarioRepository.existe(usuario_oid, sesion):
            raise RecursoNoEncontrado("No existe el usuario indicado.")
        # Actualizar el promedio también confirma que el destino existe: una lectura menos.
        if not await DestinoRepository.sumar_calificacion(destino_oid, datos.calificacion, sesion):
            raise RecursoNoEncontrado("No existe el destino indicado.")
        return await ResenaRepository.insertar(documento, sesion)

    # La reseña y el promedio del destino se aplican juntos: no queda una reseña sin contar.
    documento["_id"] = await BaseRepository.en_transaccion(operacion)
    return Resena.model_validate(documento_publico(documento))
