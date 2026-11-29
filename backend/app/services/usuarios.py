from datetime import date, datetime
from typing import Any

from app.models.usuario import EntradaHistorial
from app.repository.usuarios import UsuarioRepository


def _fecha(valor: Any) -> str:
    if isinstance(valor, datetime):
        return valor.isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    return str(valor or "")


def _entrada(datos: dict[str, Any]) -> EntradaHistorial:
    return EntradaHistorial(
        consulta=str(datos.get("consulta") or ""),
        respuesta=str(datos.get("respuesta") or ""),
        fecha=_fecha(datos.get("fecha")),
    )


async def listar_historial(usuario_id: str) -> list[EntradaHistorial]:
    """Devuelve las consultas de un usuario, de la más reciente a la más antigua."""
    entradas = await UsuarioRepository.historial(usuario_id)
    return [_entrada(entrada) for entrada in entradas if isinstance(entrada, dict)]
