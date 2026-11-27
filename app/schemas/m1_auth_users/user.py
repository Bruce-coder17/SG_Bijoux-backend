"""Esquemas Pydantic de usuario y registro para SG Bijoux."""

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.security import validate_password_policy


class RegisterRequest(BaseModel):
    """Datos enviados para registrar una nueva cuenta de cliente (E-001)."""

    full_name: str = Field(min_length=3, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=16)
    phone: str = Field(min_length=5, max_length=60)
    address: str = Field(min_length=5, max_length=60)

    @field_validator("password")
    @classmethod
    def check_password(cls, value: str) -> str:
        """Aplica la regla de SG Bijoux: 8-16 caracteres, mayúscula, minúscula y número."""
        validate_password_policy(value)
        return value


class UserResponse(BaseModel):
    """Información pública de un usuario registrado (nunca incluye password_p)."""

    model_config = ConfigDict(from_attributes=True)

    id_persona: int
    per_nombre: str
    per_apellido: str
    per_correo: EmailStr
    user_name: str
    rol: str