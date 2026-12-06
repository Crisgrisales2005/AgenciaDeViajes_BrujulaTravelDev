"""Reservas: consulta (HU-CAT-003), creación (HU-CAT-004), cancelación (HU-CAT-005) y pagos (HU-CAT-006).

Fechas: el servidor trabaja en UTC, igual que BaseRepository al devolver YYYY-MM-DD.
"""

from datetime import UTC, datetime, time
from typing import Any

from bson import ObjectId

from app.models.reserva import PagoNuevo, PasajeroNuevo, Reserva, ReservaNueva
from app.repository.agentes import AgenteRepository
from app.repository.base import BaseRepository
from app.repository.paquetes import PaqueteRepository
from app.repository.reservas import ReservaRepository
from app.repository.usuarios import UsuarioRepository
from app.services.errors import ConsultaInvalida, Conflicto, RecursoNoEncontrado


def _numero(valor: float) -> int | float:
    """Guarda 500000 y no 500000.0 cuando el monto es entero."""
    return int(valor) if float(valor).is_integer() else valor


def _pasajero(pasajero: PasajeroNuevo) -> dict[str, Any]:
    datos: dict[str, Any] = {"nombre": pasajero.nombre, "documento": pasajero.documento}
    if pasajero.fecha_nacimiento:
        datos["fecha_nacimiento"] = datetime.combine(pasajero.fecha_nacimiento, time())
    return datos


def vista(documento: dict[str, Any]) -> Reserva:
    pagos = documento.get("pagos") or []
    pagado = sum(pago.get("monto", 0) for pago in pagos)
    total = documento.get("total", 0)
    return Reserva.model_validate(
        {**documento, "pagos": pagos, "total_pagado": _numero(pagado), "saldo_pendiente": _numero(total - pagado)}
    )


async def listar(skip: int, limit: int) -> list[Reserva]:
    return [vista(documento) for documento in await ReservaRepository.listar(skip=skip, limit=limit)]


async def de_usuario(usuario_id: str, skip: int, limit: int) -> list[Reserva]:
    usuario_oid = UsuarioRepository._id_valido(usuario_id)
    if not await UsuarioRepository.existe(usuario_oid):
        raise RecursoNoEncontrado("No existe un usuario con ese identificador.")
    documentos = await ReservaRepository.de_usuario(usuario_oid, skip=skip, limit=limit)
    return [vista(documento) for documento in documentos]


async def obtener(reserva_id: str) -> Reserva:
    documento = await ReservaRepository.find_by_id(reserva_id)
    if documento is None:
        raise RecursoNoEncontrado("No existe esa reserva.")
    return vista(documento)


async def crear(datos: ReservaNueva) -> Reserva:
    usuario_oid = BaseRepository._id_valido(datos.usuario_id)
    agente_oid = BaseRepository._id_valido(datos.agente_id)
    paquete_oid = BaseRepository._id_valido(datos.paquete_id)
    ahora = datetime.now(UTC).replace(tzinfo=None)  # Mongo guarda UTC sin zona
    if datos.fecha_viaje < ahora.date():
        raise ConsultaInvalida("La fecha de viaje no puede ser anterior a la fecha de la reserva.")
    # Un viaje para hoy se guarda con la hora de la reserva, para cumplir fecha_viaje >= fecha_reserva.
    fecha_viaje = max(datetime.combine(datos.fecha_viaje, time()), ahora)
    pasajeros = [_pasajero(p) for p in datos.pasajeros]
    cantidad = len(pasajeros)

    async def operacion(sesion: Any) -> ObjectId:
        if not await UsuarioRepository.existe(usuario_oid, sesion):
            raise RecursoNoEncontrado("No existe el usuario indicado.")
        if not await AgenteRepository.existe(agente_oid, sesion):
            raise RecursoNoEncontrado("No existe el agente indicado.")
        paquete = await PaqueteRepository.descontar_cupos(paquete_oid, cantidad, sesion)
        if paquete is None:
            disponibles = await PaqueteRepository.cupos(paquete_oid, sesion)
            if disponibles is None:
                raise RecursoNoEncontrado("No existe el paquete indicado.")
            raise Conflicto(f"No hay cupos suficientes: quedan {disponibles} y la reserva pide {cantidad}.")
        precio = paquete["precio"]
        return await ReservaRepository.insertar(
            {
                "usuario_id": usuario_oid,
                "agente_id": agente_oid,
                "paquete_id": paquete_oid,
                "paquete_nombre": paquete["nombre"],  # copia: no cambia si el paquete se renombra
                "precio_pactado": precio,  # el precio pactado no cambia si el paquete se actualiza
                "total": precio * cantidad,
                "fecha_reserva": ahora,
                "fecha_viaje": fecha_viaje,
                "estado": "pendiente",
                "pasajeros": pasajeros,
                "pagos": [],
            },
            sesion,
        )

    # Descontar cupos e insertar la reserva van en la misma transacción: si falla una, no se aplica ninguna.
    reserva_id = await BaseRepository.en_transaccion(operacion)
    return await obtener(str(reserva_id))


async def cancelar(reserva_id: str) -> Reserva:
    reserva_oid = BaseRepository._id_valido(reserva_id)

    async def operacion(sesion: Any) -> None:
        anterior = await ReservaRepository.cancelar(reserva_oid, sesion)
        if anterior is None:
            estado = await ReservaRepository.estado(reserva_oid, sesion)
            if estado is None:
                raise RecursoNoEncontrado("No existe esa reserva.")
            if estado == "cancelada":
                raise Conflicto("La reserva ya está cancelada; los cupos ya se devolvieron.")
            raise Conflicto("No se puede cancelar una reserva completada.")
        await PaqueteRepository.devolver_cupos(anterior["paquete_id"], len(anterior.get("pasajeros") or []), sesion)

    # Cambiar el estado y devolver los cupos van en la misma transacción.
    await BaseRepository.en_transaccion(operacion)
    return await obtener(reserva_id)


async def registrar_pago(reserva_id: str, datos: PagoNuevo) -> Reserva:
    reserva_oid = BaseRepository._id_valido(reserva_id)
    pago = {"fecha": datetime.now(UTC).replace(tzinfo=None), "monto": _numero(datos.monto), "metodo": datos.metodo}
    documento = await ReservaRepository.agregar_pago(reserva_oid, pago)
    if documento is not None:
        return vista(documento)

    # No se agregó: se lee la reserva solo para explicar por qué.
    actual = await ReservaRepository.find_by_id(reserva_id)
    if actual is None:
        raise RecursoNoEncontrado("No existe esa reserva.")
    if actual.get("estado") == "cancelada":
        raise Conflicto("No se registran pagos en reservas canceladas.")
    saldo = vista(actual).saldo_pendiente
    raise Conflicto(f"El pago supera el saldo pendiente ({saldo}).")
