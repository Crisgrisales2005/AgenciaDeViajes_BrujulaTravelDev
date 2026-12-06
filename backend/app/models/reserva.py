from datetime import date
from typing import Literal

from pydantic import BaseModel, Field

# Decisiones abiertas del documento de HU, resueltas con lo que ya dice el validador (CONFIG de
# scripts/mongodb/crear_colecciones.js). Si el grupo las cambia, se cambian aquí y en el script.
EstadoReserva = Literal["pendiente", "confirmada", "pagada", "cancelada", "completada"]
MetodoPago = Literal["tarjeta", "transferencia", "efectivo", "pse"]


class Pasajero(BaseModel):
    nombre: str
    documento: str
    fecha_nacimiento: str | None = None


class Pago(BaseModel):
    fecha: str
    monto: int | float
    metodo: str


class Reserva(BaseModel):
    id: str
    usuario_id: str
    agente_id: str
    paquete_id: str
    paquete_nombre: str = Field(description="Copiado al reservar; no cambia si el paquete se renombra.")
    precio_pactado: int | float = Field(description="Precio por persona pactado al reservar.")
    total: int | float
    fecha_reserva: str = Field(description="YYYY-MM-DD")
    fecha_viaje: str = Field(description="YYYY-MM-DD")
    estado: EstadoReserva
    pasajeros: list[Pasajero]
    pagos: list[Pago] = []
    total_pagado: int | float = Field(description="Suma de los pagos (calculada, no se guarda).")
    saldo_pendiente: int | float = Field(description="total - total_pagado (calculado, no se guarda).")


class PasajeroNuevo(BaseModel):
    nombre: str = Field(min_length=1)
    documento: str = Field(min_length=1)
    fecha_nacimiento: date | None = None


class ReservaNueva(BaseModel):
    usuario_id: str
    agente_id: str
    paquete_id: str
    fecha_viaje: date = Field(description="YYYY-MM-DD; no puede ser anterior a hoy.")
    pasajeros: list[PasajeroNuevo] = Field(min_length=1, description="Al menos un pasajero.")


class PagoNuevo(BaseModel):
    monto: float = Field(ge=0.01, description="Mayor que cero.")
    metodo: MetodoPago
