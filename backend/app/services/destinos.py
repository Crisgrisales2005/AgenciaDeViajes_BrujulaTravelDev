from typing import Any

from app.models.destino import Destino, UbicacionDestino
from app.repository.destinos import DestinoRepository
from app.services.errors import RecursoNoEncontrado


def vista(documento: dict[str, Any]) -> Destino:
    """La ciudad que pinta la interfaz es la región y, si no hay, el país."""
    ubicacion = documento.get("ubicacion") or {}
    ciudad = str(ubicacion.get("region") or ubicacion.get("pais") or "")
    return Destino(
        id=str(documento.get("id") or ""),
        nombre=str(documento.get("nombre") or ""),
        ciudad=ciudad,
        descripcion=str(documento.get("descripcion") or ""),
        ubicacion=UbicacionDestino(
            pais=str(ubicacion.get("pais") or ""),
            region=ubicacion.get("region"),
        ),
    )


async def listar() -> list[Destino]:
    documentos = await DestinoRepository.find_all()
    return [vista(documento) for documento in documentos]


async def obtener(destino_id: str) -> Destino:
    documento = await DestinoRepository.find_by_id(destino_id)
    if documento is None:
        raise RecursoNoEncontrado("No existe ese destino.")
    return vista(documento)
