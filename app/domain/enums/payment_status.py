"""Estados del pago de un pedido."""

from enum import Enum


class PaymentStatus(str, Enum):
    """Ciclo de vida del pago, desde la selección del método hasta su verificación."""

    PENDIENTE = "PENDIENTE"
    EN_VERIFICACION = "EN_VERIFICACION"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"