import re
from dataclasses import dataclass
from typing import Protocol

from app.config import settings

# Valores de la Primera Entrega, sección 6.1, leídos desde .env.
TAMANO_FIXED = settings.chunk_size
SOLAPE_FIXED = settings.chunk_overlap
MAX_ORACIONES = settings.sentence_max
SOLAPE_ORACIONES = settings.sentence_overlap
MAX_TOKENS = settings.max_tokens_chunk

ESTRATEGIA_FIXED = "fixed-size"
ESTRATEGIA_ORACIONES = "sentence-aware"
ESTRATEGIAS = (ESTRATEGIA_FIXED, ESTRATEGIA_ORACIONES)

_SEPARADOR_ORACIONES = re.compile(r"(?<=[.!?])\s+|\n+")


class Tokenizador(Protocol):
    """Cuenta y reconstruye texto. En producción es el del modelo de embeddings."""

    def codificar(self, texto: str) -> list[int]:
        """Devuelve los ids de token del texto, sin tokens especiales."""

    def decodificar(self, tokens: list[int]) -> str:
        """Reconstruye el texto de una ventana de ids."""


class OracionDemasiadoLarga(Exception):
    """Una oración supera los 512 tokens que acepta el validador de chunks."""


@dataclass(frozen=True)
class Fragmento:
    texto: str
    n_tokens: int


def fragmentar(texto: str, estrategia: str, tokenizador: Tokenizador) -> list[Fragmento]:
    """Parte el texto con la estrategia pedida. No descarga modelos ni escribe en MongoDB."""
    limpio = texto.strip()
    if not limpio:
        return []
    if estrategia == ESTRATEGIA_FIXED:
        return _fixed_size(limpio, tokenizador)
    if estrategia == ESTRATEGIA_ORACIONES:
        return _sentence_aware(limpio, tokenizador)
    raise ValueError(f"Estrategia de chunking desconocida: {estrategia}")


def _fixed_size(texto: str, tokenizador: Tokenizador) -> list[Fragmento]:
    tokens = tokenizador.codificar(texto)
    if not tokens:
        return []

    paso = TAMANO_FIXED - SOLAPE_FIXED
    if paso < 1:
        raise ValueError("CHUNK_OVERLAP tiene que ser menor que CHUNK_SIZE.")
    fragmentos: list[Fragmento] = []
    inicio = 0
    while inicio < len(tokens):
        ventana = tokens[inicio : inicio + TAMANO_FIXED]
        texto_chunk = tokenizador.decodificar(ventana).strip()
        if texto_chunk:
            fragmentos.append(Fragmento(texto_chunk, len(tokenizador.codificar(texto_chunk))))
        if inicio + TAMANO_FIXED >= len(tokens):
            break
        inicio += paso
    return fragmentos


def _sentence_aware(texto: str, tokenizador: Tokenizador) -> list[Fragmento]:
    oraciones = [parte.strip() for parte in _SEPARADOR_ORACIONES.split(texto) if parte.strip()]
    if not oraciones:
        return []

    for oracion in oraciones:
        if len(tokenizador.codificar(oracion)) > MAX_TOKENS:
            raise OracionDemasiadoLarga(
                "Una oración supera 512 tokens. La Primera Entrega no define otro corte."
            )

    fragmentos: list[Fragmento] = []
    inicio = 0
    total = len(oraciones)
    while inicio < total:
        grupo: list[str] = []
        cursor = inicio
        while cursor < total and len(grupo) < MAX_ORACIONES:
            candidata = " ".join([*grupo, oraciones[cursor]])
            if len(tokenizador.codificar(candidata)) > MAX_TOKENS:
                break
            grupo.append(oraciones[cursor])
            cursor += 1

        if not grupo:
            raise OracionDemasiadoLarga(
                "Una oración supera 512 tokens. La Primera Entrega no define otro corte."
            )

        texto_chunk = " ".join(grupo)
        fragmentos.append(Fragmento(texto_chunk, len(tokenizador.codificar(texto_chunk))))

        if cursor >= total:
            break
        if cursor - inicio <= SOLAPE_ORACIONES:
            inicio = cursor
        else:
            inicio = cursor - SOLAPE_ORACIONES
    return fragmentos
