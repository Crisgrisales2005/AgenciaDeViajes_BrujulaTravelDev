from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.services.errors import (
    BaseDeDatosNoDisponible,
    Conflicto,
    ConsultaInvalida,
    IdentificadorInvalido,
    ProveedorNoDisponible,
    RecursoNoEncontrado,
)


def cuerpo_error(codigo: str, mensaje: str) -> dict[str, str]:
    """Arma el JSON que comparten 404, 422 y 503."""
    return {"error": codigo, "mensaje": mensaje}


def _mensaje(exc: Exception) -> str:
    texto = str(exc).strip()
    if texto:
        return texto
    return (exc.__doc__ or "").strip()


def _registrar(
    app: FastAPI,
    exc_type: type[Exception],
    status: int,
    codigo: str,
) -> None:
    async def manejador(_: Request, exc: Exception) -> JSONResponse:
        return JSONResponse(status_code=status, content=cuerpo_error(codigo, _mensaje(exc)))

    app.add_exception_handler(exc_type, manejador)


def registrar_manejadores(app: FastAPI) -> None:
    """Traduce las excepciones de dominio a HTTP. Los recursos no lo repiten."""
    _registrar(app, RecursoNoEncontrado, 404, "recurso_no_encontrado")
    _registrar(app, BaseDeDatosNoDisponible, 503, "base_de_datos_no_disponible")
    _registrar(app, IdentificadorInvalido, 422, "identificador_invalido")
    _registrar(app, ConsultaInvalida, 422, "consulta_invalida")
    _registrar(app, Conflicto, 409, "conflicto")
    _registrar(app, ProveedorNoDisponible, 503, "proveedor_no_disponible")
