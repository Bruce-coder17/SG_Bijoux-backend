"""Roles del sistema SG Bijoux centralizados como Enum."""

from enum import Enum


class UserRole(str, Enum):
    """Roles autorizados para operar en SG Bijoux."""

    SUPER_ADMIN = "SUPER_ADMIN"
    ADMIN = "ADMIN"
    VENDEDOR = "VENDEDOR"
    CLIENTE = "CLIENTE"