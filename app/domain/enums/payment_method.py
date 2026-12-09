"""Métodos de pago disponibles en SG Bijoux."""

from enum import Enum


class PaymentMethod(str, Enum):
    """Métodos de pago que el cliente puede seleccionar."""

    NEQUI = "NEQUI"
    DAVIPLATA = "DAVIPLATA"
    BANCOLOMBIA = "BANCOLOMBIA"