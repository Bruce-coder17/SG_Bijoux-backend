"""Esquemas Pydantic para inicio de sesión y respuesta JWT."""

from typing import Literal
from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    """Credenciales enviadas por el usuario para iniciar sesión (E-002)."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class TokenResponse(BaseModel):
    """Token JWT emitido tras autenticarse correctamente."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int