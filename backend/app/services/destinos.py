from typing import Any

from app.models.destino import Destino, UbicacionDestino
from app.repository.destinos import DestinoRepository
from app.services.errors import RecursoNoEncontrado


def vista(documento: dict[str, Any]) -> Destino:
    """Pasa el documento al modelo sin inventar campos: la región puede no existir."""
    ubicacion = documento.get("ubicacion") or {}
    return Destino(
        id=str(documento.get("id") or ""),
        nombre=str(documento.get("nombre") or ""),
        descripcion=str(documento.get("descripcion") or ""),
        ubicacion=UbicacionDestino(
            pais=str(ubicacion.get("pais") or ""),
            region=ubicacion.get("region"),
        ),
        calificacion_promedio=documento.get("calificacion_promedio"),
        total_resenas=documento.get("total_resenas"),
    )


async def listar(skip: int = 0, limit: int = 100) -> list[Destino]:
    documentos = await DestinoRepository.listar(skip=skip, limit=limit)
    return [vista(documento) for documento in documentos]


async def obtener(destino_id: str) -> Destino:
    documento = await DestinoRepository.find_by_id(destino_id)
    if documento is None:
        raise RecursoNoEncontrado("No existe ese destino.")
    return vista(documento)
