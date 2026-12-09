"""Estados del pedido que intervienen en el flujo de pago (Módulo 4).

Coordinar con el Módulo 3: el pedido nace como PENDIENTE_PAGO y el resto de
estados deben acordarse entre ambos módulos.
"""

from enum import Enum


class OrderStatus(str, Enum):
    """Estados del pedido usados por las operaciones de pago."""

    PENDIENTE_PAGO = "PENDIENTE_PAGO"
    PAGO_EN_VERIFICACION = "PAGO_EN_VERIFICACION"