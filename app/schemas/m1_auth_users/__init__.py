"""Exportación centralizada de esquemas del Módulo 1."""

from app.schemas.m1_auth_users.auth import (
    LoginRequest,
    PasswordRecoveryRequest,
    PasswordRecoveryResponse,
    TokenResponse,
)
from app.schemas.m1_auth_users.user import RegisterRequest, UserResponse

__all__ = [
    "LoginRequest",
    "PasswordRecoveryRequest",
    "PasswordRecoveryResponse",
    "TokenResponse",
    "RegisterRequest",
    "UserResponse",
]