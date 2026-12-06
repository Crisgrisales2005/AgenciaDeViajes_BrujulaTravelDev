from typing import Any

from app.models.paquete import Paquete
from app.repository.paquetes import PaqueteRepository
from app.services.errors import RecursoNoEncontrado


def vista(documento: dict[str, Any]) -> Paquete:
    """Ordena los días y, dentro de cada día, las actividades por hora (HH:MM ordena como texto)."""
    itinerario = sorted(documento.get("itinerario") or [], key=lambda dia: dia.get("dia", 0))
    for dia in itinerario:
        dia["actividades"] = sorted(dia.get("actividades") or [], key=lambda a: a.get("hora", ""))
    return Paquete.model_validate({**documento, "itinerario": itinerario, "cupos": documento.get("cupos", 0)})


async def obtener(paquete_id: str) -> Paquete:
    """Una sola lectura: todo lo que muestra el detalle está embebido en el paquete."""
    documento = await PaqueteRepository.find_by_id(paquete_id)
    if documento is None:
        raise RecursoNoEncontrado("No existe ese paquete.")
    return vista(documento)
