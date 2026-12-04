# Schemas de validación y respuesta para gestión de usuarios en SG Bijoux
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


class UserCreate(BaseModel):
    # Datos personales (tabla personas) y de acceso (tabla usuario)
    per_nombre: str = Field(..., min_length=2, max_length=100)
    per_apellido: str = Field(..., min_length=2, max_length=100)
    per_correo: EmailStr
    per_telefono: Optional[str] = Field(default=None, max_length=30)
    per_direccion: Optional[str] = Field(default=None, max_length=255)
    user_name: str = Field(..., min_length=3, max_length=60)
    password: str = Field(..., min_length=8, max_length=16)
    role_name: str = Field(..., min_length=2, max_length=50)

    @field_validator("role_name")
    @classmethod
    def forbid_super_admin_creation(cls, value: str) -> str:
        # Impide crear otro SUPER_ADMIN desde la gestión ordinaria de usuarios
        normalized = value.strip().upper()
        if normalized == "SUPER_ADMIN":
            raise ValueError("El SUPER_ADMIN no se puede crear desde este endpoint.")
        return normalized

    @field_validator("password")
    @classmethod
    def validate_password_policy(cls, value: str) -> str:
        # Exige mayúscula, minúscula y número junto con longitud de 8 a 16 caracteres
        if not any(c.isupper() for c in value):
            raise ValueError("La contraseña debe incluir al menos una letra mayúscula.")
        if not any(c.islower() for c in value):
            raise ValueError("La contraseña debe incluir al menos una letra minúscula.")
        if not any(c.isdigit() for c in value):
            raise ValueError("La contraseña debe incluir al menos un número.")
        return value    


class UserUpdate(BaseModel):
    # Campos editables desde gestión de usuarios (sin asignar SUPER_ADMIN)
    per_nombre: Optional[str] = Field(default=None, min_length=2, max_length=100)
    per_apellido: Optional[str] = Field(default=None, min_length=2, max_length=100)
    per_correo: Optional[EmailStr] = None
    per_telefono: Optional[str] = Field(default=None, max_length=30)
    per_direccion: Optional[str] = Field(default=None, max_length=255)
    user_name: Optional[str] = Field(default=None, min_length=3, max_length=60)
    role_name: Optional[str] = Field(default=None, min_length=2, max_length=50)

    @field_validator("role_name")
    @classmethod
    def forbid_super_admin_role(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        normalized = value.strip().upper()
        if normalized == "SUPER_ADMIN":
            raise ValueError("No se puede asignar el rol SUPER_ADMIN desde este endpoint.")
        return normalized

class UserStatusUpdate(BaseModel):
    # Indica si el usuario queda activo o desactivado
    is_active: bool


class UserResponse(BaseModel):
    # Respuesta pública sin contraseña
    model_config = ConfigDict(from_attributes=True)

    id_usuario: int
    id_persona: int
    user_name: str
    per_nombre: str
    per_apellido: str
    per_correo: EmailStr
    role_name: str
    is_active: bool
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None