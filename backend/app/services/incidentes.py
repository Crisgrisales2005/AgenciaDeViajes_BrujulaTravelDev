"""Incidentes: los de un usuario (HU-RES-004) y las soluciones de un agente (HU-RES-005)."""

from typing import Any

from app.models.incidente import Incidente, SolucionDeAgente
from app.repository.agentes import AgenteRepository
from app.repository.incidentes import IncidenteRepository
from app.repository.usuarios import UsuarioRepository
from app.services.errors import RecursoNoEncontrado


async def de_usuario(usuario_id: str, skip: int, limit: int) -> list[Incidente]:
    usuario_oid = UsuarioRepository._id_valido(usuario_id)
    if not await UsuarioRepository.existe(usuario_oid):
        raise RecursoNoEncontrado("No existe un usuario con ese identificador.")
    documentos = await IncidenteRepository.de_usuario(usuario_oid, skip=skip, limit=limit)
    # El validador garantiza que un incidente abierto no tiene solución; aquí no se inventa una.
    return [Incidente.model_validate(documento) for documento in documentos]


def _solucion(documento: dict[str, Any], agente_nombre: str | None) -> SolucionDeAgente:
    solucion = documento.get("solucion") or {}
    return SolucionDeAgente(
        incidente_id=documento["id"],
        reserva_id=documento["reserva_id"],
        tipo=documento["tipo"],
        prioridad=documento["prioridad"],
        fecha_reporte=documento["fecha_reporte"],
        fecha_solucion=solucion.get("fecha", ""),
        solucion=solucion.get("descripcion", ""),
        agente_nombre=agente_nombre,
    )


async def soluciones_de_agente(agente_id: str, skip: int, limit: int, incluir_agente: bool) -> list[SolucionDeAgente]:
    """Sin incluir_agente basta una consulta a incidentes; agentes solo se lee si la página sale vacía
    (para distinguir 404 de []) o si se pide el nombre, que no está copiado en el incidente.
    """
    agente_oid = AgenteRepository._id_valido(agente_id)
    agente_nombre = None
    if incluir_agente:
        agente_nombre = await AgenteRepository.nombre(agente_oid)
        if agente_nombre is None:
            raise RecursoNoEncontrado("No existe un agente con ese identificador.")

    documentos = await IncidenteRepository.resueltos_por(agente_oid, skip=skip, limit=limit)
    if not documentos and not incluir_agente and not await AgenteRepository.existe(agente_oid):
        raise RecursoNoEncontrado("No existe un agente con ese identificador.")
    return [_solucion(documento, agente_nombre) for documento in documentos]
