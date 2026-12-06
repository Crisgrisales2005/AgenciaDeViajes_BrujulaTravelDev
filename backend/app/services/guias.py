from datetime import date, datetime
from typing import Any

from bson import ObjectId

from app.models.guia import DestinoGuia, FuenteGuia, Guia, GuiaConFotos, ImagenGuia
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
        autor=datos.get("autor") or None,
        licencia=datos.get("licencia") or None,
    )


def _fuente(datos: Any) -> FuenteGuia | None:
    if not isinstance(datos, dict) or not datos.get("url"):
        return None
    return FuenteGuia(
        nombre=_texto(datos.get("nombre")),
        url=_texto(datos.get("url")),
        licencia=_texto(datos.get("licencia")),
        autor=datos.get("autor") or None,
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
        fuente=_fuente(documento.get("fuente")),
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


async def listar(skip: int = 0, limit: int = 100, con_imagenes: bool = False) -> list[GuiaConFotos]:
    # con_imagenes: la pantalla de destinos solo necesita las guías que traen fotos.
    filtro = {"imagenes.0": {"$exists": True}} if con_imagenes else None
    documentos = await GuiaRepository.find_all(
        filtro=filtro, skip=skip, limit=limit, excluir=["contenido"], orden=[("_id", 1)]
    )
    return [resumen(documento) for documento in documentos]


async def obtener(guia_id: str) -> Guia:
    documento = await GuiaRepository.find_by_id(guia_id)
    if documento is None:
        raise RecursoNoEncontrado("No existe esa guía.")
    return vista(documento)
