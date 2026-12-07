import logging
import threading
from typing import Protocol

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

# Un hilo a la vez carga o usa los modelos: la precarga del arranque y las búsquedas no se pisan.
_CANDADO = threading.RLock()


def _unitario(vector):
    norma = float(vector @ vector) ** 0.5
    return vector / norma if norma else vector


def _abrir(nombre: str):
    """Abre el modelo desde la caché local. Solo consulta a Hugging Face si aún no está descargado."""
    from sentence_transformers import SentenceTransformer

    try:
        return SentenceTransformer(nombre, local_files_only=True)
    except Exception:
        return SentenceTransformer(nombre)


class Incrustador(Protocol):
    """Tokeniza e incrusta. Las pruebas pasan un doble que no descarga nada."""

    def codificar(self, texto: str) -> list[int]:
        """Ids de token del texto, sin tokens especiales."""

    def decodificar(self, tokens: list[int]) -> str:
        """Texto de una ventana de ids."""

    def incrustar(self, textos: list[str]) -> list[list[float]]:
        """Un vector por texto, con las dimensiones de EMBEDDING_DIMENSIONS."""


class IncrustadorMiniLM:
    """Carga EMBEDDING_MODEL la primera vez que se usa y lo reutiliza."""

    _compartido = None
    _compartido_nombre: str | None = None

    def __init__(self, modelo: str | None = None, dimensiones: int | None = None) -> None:
        self.modelo = modelo or settings.embedding_model
        self.dimensiones = dimensiones or settings.embedding_dimensions
        self._modelo = None

    def _cargar(self):
        with _CANDADO:
            if self._modelo is None:
                if (
                    IncrustadorMiniLM._compartido is None
                    or IncrustadorMiniLM._compartido_nombre != self.modelo
                ):
                    IncrustadorMiniLM._compartido = _abrir(self.modelo)
                    IncrustadorMiniLM._compartido_nombre = self.modelo
                self._modelo = IncrustadorMiniLM._compartido
            return self._modelo

    def codificar(self, texto: str) -> list[int]:
        tokenizador = self._cargar().tokenizer
        return list(tokenizador.encode(texto, add_special_tokens=False))

    def decodificar(self, tokens: list[int]) -> str:
        tokenizador = self._cargar().tokenizer
        return tokenizador.decode(list(tokens), skip_special_tokens=True)

    def incrustar(self, textos: list[str]) -> list[list[float]]:
        if not textos:
            return []
        with _CANDADO:
            vectores = self._cargar().encode(
                textos,
                convert_to_numpy=True,
                show_progress_bar=False,
            )
        filas = vectores.tolist()
        if filas and isinstance(filas[0], float):
            filas = [filas]
        if any(len(fila) != self.dimensiones for fila in filas):
            raise ValueError(
                f"El modelo {self.modelo} no devolvió vectores de {self.dimensiones} dimensiones."
            )
        return filas


class IncrustadorCLIP:
    """Carga EMBEDDING_IMAGE_MODEL la primera vez que se usa y lo reutiliza.

    El texto de una consulta pasa además por EMBEDDING_IMAGE_TEXT_MODEL, que entiende español
    y escribe en el mismo espacio que las imágenes.
    """

    _compartido = None
    _compartido_nombre: str | None = None
    _texto_compartido = None
    _texto_compartido_nombre: str | None = None

    def __init__(
        self,
        modelo: str | None = None,
        dimensiones: int | None = None,
        modelo_texto: str | None = None,
    ) -> None:
        self.modelo = modelo or settings.embedding_image_model
        self.modelo_texto = modelo_texto or settings.embedding_image_text_model
        self.dimensiones = dimensiones or settings.embedding_image_dimensions
        self._modelo = None
        self._modelo_texto = None

    def _cargar(self):
        with _CANDADO:
            if self._modelo is None:
                if (
                    IncrustadorCLIP._compartido is None
                    or IncrustadorCLIP._compartido_nombre != self.modelo
                ):
                    IncrustadorCLIP._compartido = _abrir(self.modelo)
                    IncrustadorCLIP._compartido_nombre = self.modelo
                self._modelo = IncrustadorCLIP._compartido
            return self._modelo

    def _cargar_texto(self):
        if self.modelo_texto == self.modelo:
            return self._cargar()
        with _CANDADO:
            if self._modelo_texto is None:
                if (
                    IncrustadorCLIP._texto_compartido is None
                    or IncrustadorCLIP._texto_compartido_nombre != self.modelo_texto
                ):
                    IncrustadorCLIP._texto_compartido = _abrir(self.modelo_texto)
                    IncrustadorCLIP._texto_compartido_nombre = self.modelo_texto
                self._modelo_texto = IncrustadorCLIP._texto_compartido
            return self._modelo_texto

    def _vector(self, vectores) -> list[float]:
        filas = vectores.tolist()
        if filas and isinstance(filas[0], float):
            filas = [filas]
        if len(filas) != 1 or len(filas[0]) != self.dimensiones:
            raise ValueError(
                f"El modelo {self.modelo} no devolvió un vector de {self.dimensiones} dimensiones."
            )
        return filas[0]

    def incrustar_texto(self, texto: str) -> list[float]:
        with _CANDADO:
            vector = self._cargar().encode(
                [texto],
                convert_to_numpy=True,
                show_progress_bar=False,
            )[0]
            if self.modelo_texto != self.modelo:
                # CLIP aprendió con pies de foto en inglés. El otro codificador se entrenó para dar
                # el mismo vector en otros idiomas. Se promedian: en la evaluación con 22 consultas
                # en español la mezcla acertó más que cualquiera de los dos por separado.
                otro = self._cargar_texto().encode(
                    [texto],
                    convert_to_numpy=True,
                    show_progress_bar=False,
                )[0]
                vector = (_unitario(vector) + _unitario(otro)) / 2
        return self._vector(vector)

    def incrustar_imagen(self, contenido: bytes) -> list[float]:
        from io import BytesIO

        from PIL import Image

        imagen = Image.open(BytesIO(contenido)).convert("RGB")
        with _CANDADO:
            vectores = self._cargar().encode(
                [imagen],
                convert_to_numpy=True,
                show_progress_bar=False,
            )
        return self._vector(vectores)


def precargar() -> None:
    """Deja los modelos en memoria. Sin esto, la primera búsqueda espera a que carguen."""
    clip = IncrustadorCLIP()
    pasos = (
        (settings.embedding_model, IncrustadorMiniLM()._cargar),
        (clip.modelo, clip._cargar),
        (clip.modelo_texto, clip._cargar_texto),
    )
    for nombre, cargar in pasos:
        try:
            cargar()
        except Exception:
            logger.warning(
                "No se pudo precargar %s. Se volverá a intentar en la primera búsqueda.",
                nombre,
                exc_info=True,
            )


class _TokenizadorPalabras:
    """Cuenta palabras. Groq no devuelve los ids del modelo para poder cortar el texto."""

    def __init__(self) -> None:
        self._a_id: dict[str, int] = {}
        self._a_palabra: dict[int, str] = {}

    def codificar(self, texto: str) -> list[int]:
        ids: list[int] = []
        for palabra in texto.split():
            if palabra not in self._a_id:
                nuevo = len(self._a_id) + 1
                self._a_id[palabra] = nuevo
                self._a_palabra[nuevo] = palabra
            ids.append(self._a_id[palabra])
        return ids

    def decodificar(self, tokens: list[int]) -> str:
        return " ".join(self._a_palabra[token] for token in tokens)


class IncrustadorGroq:
    """Pide los vectores a Groq. No descarga un modelo local."""

    _url = "https://api.groq.com/openai/v1/embeddings"

    def __init__(self, modelo: str | None = None, dimensiones: int | None = None) -> None:
        self.modelo = modelo or settings.embedding_model
        self.dimensiones = dimensiones or settings.embedding_dimensions
        self._clave = settings.groq_api_key.strip()
        self._tokens = _TokenizadorPalabras()
        if not self._clave:
            raise RuntimeError("Falta GROQ_API_KEY en backend/.env.")

    def codificar(self, texto: str) -> list[int]:
        return self._tokens.codificar(texto)

    def decodificar(self, tokens: list[int]) -> str:
        return self._tokens.decodificar(tokens)

    def incrustar(self, textos: list[str]) -> list[list[float]]:
        if not textos:
            return []
        # nomic separa documentos y consultas con este prefijo. El texto guardado no lo lleva.
        entradas = [f"search_document: {texto}" for texto in textos]
        respuesta = httpx.post(
            self._url,
            headers={"Authorization": f"Bearer {self._clave}", "Content-Type": "application/json"},
            json={"model": self.modelo, "input": entradas, "encoding_format": "float"},
            timeout=60,
        )
        if respuesta.status_code >= 400:
            raise RuntimeError(f"Groq respondió {respuesta.status_code} al crear embeddings.")
        datos = sorted(respuesta.json()["data"], key=lambda item: item["index"])
        filas = [list(item["embedding"]) for item in datos]
        if len(filas) != len(textos) or any(len(fila) != self.dimensiones for fila in filas):
            recibidas = len(filas[0]) if filas else 0
            raise ValueError(
                f"Groq devolvió vectores de {recibidas} dimensiones y la configuración espera {self.dimensiones}."
            )
        return filas
