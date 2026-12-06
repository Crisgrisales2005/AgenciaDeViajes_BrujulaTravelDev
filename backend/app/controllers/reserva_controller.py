from fastapi import APIRouter, Query

from app.models.reserva import PagoNuevo, Reserva, ReservaNueva
from app.services import reservas

router = APIRouter(prefix="/api", tags=["reservas"])

SKIP = Query(0, ge=0, description="Cuántas reservas saltar.")
LIMIT = Query(20, ge=1, le=100, description="Cuántas reservas devolver (máximo 100).")


@router.get("/reservas", response_model=list[Reserva])
async def listar_reservas(skip: int = SKIP, limit: int = LIMIT) -> list[Reserva]:
    """Reservas de la más reciente a la más antigua, como arreglo (lo que espera la interfaz)."""
    return await reservas.listar(skip, limit)


@router.get("/reservas/{reserva_id}", response_model=Reserva)
async def obtener_reserva(reserva_id: str) -> Reserva:
    return await reservas.obtener(reserva_id)


@router.get("/usuarios/{usuario_id}/reservas", response_model=list[Reserva])
async def reservas_de_usuario(usuario_id: str, skip: int = SKIP, limit: int = LIMIT) -> list[Reserva]:
    """Reservas de un usuario, de la más reciente a la más antigua. 404 si el usuario no existe."""
    return await reservas.de_usuario(usuario_id, skip, limit)


@router.post("/reservas", response_model=Reserva, status_code=201)
async def crear_reserva(datos: ReservaNueva) -> Reserva:
    """Descuenta cupos e inserta la reserva en una transacción. 409 si los cupos no alcanzan."""
    return await reservas.crear(datos)


@router.patch("/reservas/{reserva_id}/cancelar", response_model=Reserva)
async def cancelar_reserva(reserva_id: str) -> Reserva:
    """Cancela y devuelve los cupos en una transacción. 409 si ya está cancelada o completada."""
    return await reservas.cancelar(reserva_id)


@router.post("/reservas/{reserva_id}/pagos", response_model=Reserva, status_code=201)
async def registrar_pago(reserva_id: str, datos: PagoNuevo) -> Reserva:
    """Registra un pago (no lo cobra). 409 si supera el saldo o la reserva está cancelada."""
    return await reservas.registrar_pago(reserva_id, datos)
