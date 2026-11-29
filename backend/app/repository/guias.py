from typing import Any

from bson import ObjectId

from app.repository.base import BaseRepository

NOMBRE_INDICE_TEXTO = "idx_texto"

PROYECCION_TEXTO = {
    "contenido": 1,
    "idioma": 1,
    "fecha": 1,
    "etiquetas": 1,
    "destino_id": 1,
    "destino_nombre": 1,
    "score": {"$meta": "textScore"},
}


def filtro_texto(consulta: str, idioma: str | None) -> dict[str, Any]:
    """$text sobre el contenido. El idioma, si viene, se suma con AND."""
    filtro: dict[str, Any] = {"$text": {"$search": consulta}}
    if idioma:
        filtro["idioma"] = idioma
    return filtro


class GuiaRepository(BaseRepository):
    """Guías de viaje. El índice de texto es el de la Primera Entrega."""

    collection_name = "guias"

    @classmethod
    async def asegurar_indice_texto(cls) -> None:
        await cls.collection().create_index(
            [("contenido", "text")],
            name=NOMBRE_INDICE_TEXTO,
            default_language="spanish",
            language_override="idioma",
        )

    @classmethod
    async def buscar_texto(
        cls,
        consulta: str,
        limite: int,
        idioma: str | None,
    ) -> list[dict[str, Any]]:
        await cls.asegurar_indice_texto()
        cursor = cls.collection().find(filtro_texto(consulta, idioma), PROYECCION_TEXTO)
        cursor = cursor.sort([("score", {"$meta": "textScore"})]).limit(limite)
        return await cursor.to_list(length=limite)

    @classmethod
    async def miniaturas_de(cls, guia_ids: list[ObjectId]) -> dict[ObjectId, str]:
        """miniatura_url copiada en la guía, por imagen_id."""
        if not guia_ids:
            return {}
        cursor = cls.collection().find({"_id": {"$in": list(guia_ids)}}, {"imagenes": 1})
        documentos = await cursor.to_list(length=len(guia_ids))
        miniaturas: dict[ObjectId, str] = {}
        for guia in documentos:
            for imagen in guia.get("imagenes") or []:
                imagen_id = imagen.get("imagen_id")
                url = imagen.get("miniatura_url")
                if imagen_id is not None and url:
                    miniaturas[imagen_id] = url
        return miniaturas

    @classmethod
    async def titulos_de(cls, doc_ids: list[ObjectId]) -> dict[ObjectId, str]:
        """Título de cada guía, para citar la fuente sin traer el resto del documento."""
        if not doc_ids:
            return {}
        cursor = cls.collection().find({"_id": {"$in": list(doc_ids)}}, {"titulo": 1})
        documentos = await cursor.to_list(length=len(doc_ids))
        return {documento["_id"]: str(documento.get("titulo") or "") for documento in documentos}
