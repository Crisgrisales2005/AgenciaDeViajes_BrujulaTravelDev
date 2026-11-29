from typing import Protocol

import httpx

from app.config import settings
from app.services.errors import ProveedorNoDisponible

_INSTRUCCION = (
    "Eres el asistente de la agencia Brújula Travel. "
    "Responde únicamente con la información de los fragmentos. "
    "No agregues datos que no estén ahí. "
    "Responde en el idioma de la pregunta. "
    "Si los fragmentos no alcanzan para responder, di que no tienes información sobre ese tema en las guías."
)


class Generador(Protocol):
    def generar(self, pregunta: str, fragmentos: list[str]) -> str:
        """Respuesta usando solo los fragmentos, en el idioma de la pregunta."""


class GeneradorGroq:
    """Chat de Groq. No se construye si no hay fragmentos que superaron el umbral."""

    _url = "https://api.groq.com/openai/v1/chat/completions"

    def __init__(self) -> None:
        self._clave = settings.groq_api_key.strip()
        self.modelo = settings.groq_model
        if not self._clave:
            raise ProveedorNoDisponible("Falta GROQ_API_KEY en backend/.env.")

    def generar(self, pregunta: str, fragmentos: list[str]) -> str:
        contexto = "\n\n".join(f"[{indice}] {texto}" for indice, texto in enumerate(fragmentos, start=1))
        try:
            respuesta = httpx.post(
                self._url,
                headers={"Authorization": f"Bearer {self._clave}", "Content-Type": "application/json"},
                json={
                    "model": self.modelo,
                    "temperature": 0,
                    "messages": [
                        {"role": "system", "content": _INSTRUCCION},
                        {"role": "user", "content": f"Fragmentos:\n{contexto}\n\nPregunta:\n{pregunta}"},
                    ],
                },
                timeout=60,
            )
        except httpx.HTTPError as error:
            raise ProveedorNoDisponible("El modelo de lenguaje no respondió.") from error
        if respuesta.status_code >= 400:
            raise ProveedorNoDisponible("El modelo de lenguaje no respondió.")
        try:
            texto = str(respuesta.json()["choices"][0]["message"]["content"]).strip()
        except (KeyError, IndexError, TypeError, ValueError) as error:
            raise ProveedorNoDisponible("El modelo de lenguaje no respondió.") from error
        if not texto:
            raise ProveedorNoDisponible("El modelo de lenguaje no respondió.")
        return texto
