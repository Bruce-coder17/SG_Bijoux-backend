"""Esquemas Pydantic para inicio de sesión y respuesta JWT."""

from typing import Literal
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator

from app.core.security import validate_password_policy

class LoginRequest(BaseModel):
    """Credenciales enviadas por el usuario para iniciar sesión (E-002)."""

    email: EmailStr
    password: str = Field(min_length=8, max_length=16)


class TokenResponse(BaseModel):
    """Token JWT emitido tras autenticarse correctamente."""

    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int

class PasswordRecoveryRequest(BaseModel):
    """Solicitud de recuperación de contraseña en dos pasos (E-003 / SYS-FR-003)."""

    email: EmailStr
    recovery_code: str | None = Field(default=None, min_length=4, max_length=32)
    new_password: str | None = Field(default=None, min_length=8, max_length=16)

    @field_validator("new_password")
    @classmethod
    def check_new_password_policy(cls, value: str | None) -> str | None:
        """Valida la política de contraseña cuando se envía una nueva clave."""
        if value is not None:
            validate_password_policy(value)
        return value

    @model_validator(mode="after")
    def validate_two_step_payload(self) -> "PasswordRecoveryRequest":
        """Exige código y nueva contraseña juntos en el paso de restablecimiento."""
        has_code = self.recovery_code is not None
        has_password = self.new_password is not None

        if has_code != has_password:
            raise ValueError(
                "Para restablecer la contraseña debes enviar tanto recovery_code como new_password."
            )
        return self


class PasswordRecoveryResponse(BaseModel):
    """Respuesta estándar de los pasos de recuperación de contraseña."""

    step: Literal["verification_sent", "password_updated"]
    message: str