from typing import Protocol

import httpx

from app.config import settings
from app.repository.imagenes import ImagenRepository


class IncrustadorImagen(Protocol):
    modelo: str

    def incrustar_imagen(self, contenido: bytes) -> list[float]:
        """Vector CLIP de los bytes de la imagen."""


class Descargador(Protocol):
    def descargar(self, url: str) -> bytes:
        """Bytes de la imagen. No se guardan en MongoDB."""


class DescargadorHttp:
    # Wikimedia responde 403 si el User-Agent no trae un enlace o contacto (política de robots).
    _cabeceras = {"User-Agent": "BrujulaTravel/0.1 (proyecto educativo; https://www.mediawiki.org/wiki/API:Etiquette)"}

    def descargar(self, url: str) -> bytes:
        respuesta = httpx.get(url, timeout=30, follow_redirects=True, headers=self._cabeceras)
        respuesta.raise_for_status()
        if not respuesta.content:
            raise ValueError("La imagen descargada está vacía.")
        return respuesta.content


def _motivo(error: Exception) -> str:
    texto = str(error).strip() or "No se pudo procesar la imagen."
    return texto[:500]


async def copiar_en_guias() -> int:
    """Copia pie y url desde la imagen procesada hacia la guía, si ahí faltan."""
    from app.database import get_database

    base = get_database()
    actualizadas = 0
    cursor = base["guias"].find({"imagenes.0": {"$exists": True}})
    async for guia in cursor:
        cambio = False
        imagenes = []
        for imagen in guia.get("imagenes") or []:
            copia = dict(imagen)
            falta_pie = not str(copia.get("pie") or "").strip()
            falta_url = not str(copia.get("url") or "").strip()
            if (falta_pie or falta_url) and copia.get("imagen_id") is not None:
                origen = await base["chunk_imagenes"].find_one(
                    {"_id": copia["imagen_id"]},
                    {"pie": 1, "url": 1},
                )
                if origen and falta_pie and origen.get("pie"):
                    copia["pie"] = origen["pie"]
                    cambio = True
                if origen and falta_url and origen.get("url"):
                    copia["url"] = origen["url"]
                    cambio = True
            imagenes.append(copia)
        if cambio:
            await base["guias"].update_one({"_id": guia["_id"]}, {"$set": {"imagenes": imagenes}})
            actualizadas += 1
    return actualizadas


async def procesar_pendientes(
    incrustador: IncrustadorImagen,
    descargador: Descargador,
    repositorio: type[ImagenRepository] = ImagenRepository,
) -> tuple[int, int]:
    """Incrusta las imágenes pendientes. Las procesadas y las que ya fallaron se dejan igual."""
    procesadas = 0
    errores = 0
    for imagen in await repositorio.pendientes():
        try:
            contenido = descargador.descargar(str(imagen["url"]))
            vector = incrustador.incrustar_imagen(contenido)
            if len(vector) != settings.embedding_image_dimensions:
                raise ValueError(
                    f"El embedding tiene {len(vector)} dimensiones y se esperaban {settings.embedding_image_dimensions}."
                )
            await repositorio.marcar_procesada(imagen["_id"], vector, incrustador.modelo)
            procesadas += 1
        except Exception as error:
            await repositorio.marcar_error(imagen["_id"], _motivo(error))
            errores += 1
    return procesadas, errores
