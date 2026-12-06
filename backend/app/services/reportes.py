"""Reportes: ventas por agente (HU-RES-002) y destinos mejor calificados (HU-RES-003)."""

from datetime import date, datetime, time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from app.models.reporte import DestinoTop, VentasAgente
from app.repository.agentes import AgenteRepository
from app.repository.destinos import DestinoRepository
from app.services.errors import ConsultaInvalida

# Decisión abierta del documento de HU: cuentan como venta las reservas que el cliente confirmó.
# "pendiente" todavía no es una venta y "cancelada" nunca suma.
ESTADOS_VENTA = ["confirmada", "pagada", "completada"]


async def ventas(desde: date | None = None, hasta: date | None = None) -> list[VentasAgente]:
    """Rango opcional sobre fecha_reserva, con ambos días incluidos."""
    if desde and hasta and desde > hasta:
        raise ConsultaInvalida("La fecha 'desde' no puede ser posterior a 'hasta'.")
    inicio = datetime.combine(desde, time()) if desde else None
    fin = datetime.combine(hasta + timedelta(days=1), time()) if hasta else None  # exclusivo: incluye todo 'hasta'
    filas = await AgenteRepository.ventas(ESTADOS_VENTA, inicio, fin)
    return [
        VentasAgente(
            agente_id=fila["id"],
            codigo=fila["codigo"],
            nombre=fila["nombre"],
            numero_reservas=fila["numero_reservas"],
            total_vendido=fila["total_vendido"],
        )
        for fila in filas
    ]


def _un_decimal(promedio: float) -> float:
    """4.25 -> 4.3 (redondeo comercial, no el bancario de round) y siempre dentro de 1..5."""
    redondeado = float(Decimal(str(promedio)).quantize(Decimal("0.1"), rounding=ROUND_HALF_UP))
    return min(5.0, max(1.0, redondeado))


async def destinos_top(limit: int = 10) -> list[DestinoTop]:
    documentos = await DestinoRepository.mejor_calificados(limit)
    return [
        DestinoTop(
            destino_id=documento["id"],
            nombre=documento["nombre"],
            calificacion_promedio=_un_decimal(documento["calificacion_promedio"]),
            total_resenas=documento["total_resenas"],
        )
        for documento in documentos
    ]
