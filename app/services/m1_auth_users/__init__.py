"""Exporta funciones de servicio del Módulo 1."""

from app.services.m1_auth_users.auth_service import (
    AuthenticationError,
    authenticate_user,
    register_client_account,
)

__all__ = ["AuthenticationError", "authenticate_user", "register_client_account"]