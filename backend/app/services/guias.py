from datetime import date, datetime
from typing import Any

from bson import ObjectId

from app.models.guia import DestinoGuia, Guia, GuiaConFotos, ImagenGuia
from app.repository.guias import GuiaRepository
from app.services.errors import RecursoNoEncontrado


def _fecha(valor: Any) -> str:
    if isinstance(valor, datetime):
        return valor.date().isoformat()
    if isinstance(valor, date):
        return valor.isoformat()
    return str(valor or "")


def _texto(valor: Any) -> str:
    if isinstance(valor, ObjectId):
        return str(valor)
    return str(valor or "")


def _imagen(datos: dict[str, Any]) -> ImagenGuia:
    url = datos.get("url")
    return ImagenGuia(
        id=_texto(datos.get("imagen_id") or datos.get("id")),
        miniatura=_texto(datos.get("miniatura_url") or datos.get("miniatura")),
        pie=_texto(datos.get("pie")),
        url=str(url) if url else None,
    )


def vista(documento: dict[str, Any]) -> Guia:
    """Arma la guía con los datos copiados en el mismo documento."""
    etiquetas = documento.get("etiquetas") or []
    imagenes = documento.get("imagenes") or []
    return Guia(
        id=_texto(documento.get("id")),
        titulo=_texto(documento.get("titulo")),
        idioma=_texto(documento.get("idioma")),
        fecha=_fecha(documento.get("fecha")),
        contenido=_texto(documento.get("contenido")),
        etiquetas=[str(etiqueta) for etiqueta in etiquetas],
        destino=DestinoGuia(
            id=_texto(documento.get("destino_id")),
            nombre=_texto(documento.get("destino_nombre")),
        ),
        imagenes=[_imagen(imagen) for imagen in imagenes],
    )


def resumen(documento: dict[str, Any]) -> GuiaConFotos:
    imagenes = documento.get("imagenes") or []
    return GuiaConFotos(
        id=_texto(documento.get("id")),
        titulo=_texto(documento.get("titulo")),
        destino=DestinoGuia(
            id=_texto(documento.get("destino_id")),
            nombre=_texto(documento.get("destino_nombre")),
        ),
        imagenes=[_imagen(imagen) for imagen in imagenes],
    )


async def listar() -> list[GuiaConFotos]:
    documentos = await GuiaRepository.find_all(excluir=["contenido"])
    return [resumen(documento) for documento in documentos]


async def obtener(guia_id: str) -> Guia:
    documento = await GuiaRepository.find_by_id(guia_id)
    if documento is None:
        raise RecursoNoEncontrado("No existe esa guía.")
    return vista(documento)
