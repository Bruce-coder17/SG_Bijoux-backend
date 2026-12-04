from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TipoPqrs = Literal["PETICION", "QUEJA", "RECLAMO", "SUGERENCIA"]
EstadoPqrs = Literal["PENDIENTE", "EN_PROCESO", "RESUELTA", "CERRADA"]


class PqrsCreateRequest(BaseModel):
    """Datos requeridos para registrar una nueva PQRS (SYS-FR-029)."""

    tipo: TipoPqrs
    asunto: str = Field(min_length=3, max_length=140)
    descripcion: str = Field(min_length=5, max_length=3000)
    order_id: int | None = Field(default=None, gt=0)

    @field_validator("asunto", "descripcion")
    @classmethod
    def validar_texto_no_vacio(cls, value: str) -> str:
        limpio = value.strip()
        if not limpio:
            raise ValueError("El campo no puede estar vacío.")
        return limpio


class PqrsGestionarRequest(BaseModel):
    """Datos para que el vendedor responda y actualice el estado de una PQRS (SYS-FR-030)."""

    respuesta: str = Field(min_length=3, max_length=3000)
    estado: EstadoPqrs

    @field_validator("respuesta")
    @classmethod
    def validar_respuesta_no_vacia(cls, value: str) -> str:
        limpia = value.strip()
        if not limpia:
            raise ValueError("La respuesta no puede estar vacía.")
        return limpia


class PqrsResponse(BaseModel):
    """Respuesta devuelta al registrar, consultar o gestionar una PQRS."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    cliente_id: int
    order_id: int | None = None
    tipo: str
    asunto: str
    descripcion: str
    estado: str
    respuesta: str | None = None
    created_at: datetime

class DevolucionCreateRequest(BaseModel):
    """Datos para registrar una solicitud de devolución (SYS-FR-031)."""

    order_id: int = Field(gt=0)
    product_id: int = Field(gt=0)
    cantidad: int = Field(gt=0)
    motivo: str = Field(min_length=5, max_length=3000)
    evidencia_url: str = Field(min_length=5, max_length=500)

    @field_validator("motivo", "evidencia_url")
    @classmethod
    def validar_campos_no_vacios(cls, value: str) -> str:
        limpio = value.strip()
        if not limpio:
            raise ValueError("El campo no puede estar vacío.")
        return limpio


class DevolucionResponse(BaseModel):
    """Respuesta devuelta al registrar o consultar una devolución."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    codigo: str
    cliente_id: int
    order_id: int
    product_id: int
    cantidad: int
    motivo: str
    evidencia_url: str
    estado: str
    observaciones_vendedor: str | None = None
    created_at: datetime

DecisionDevolucion = Literal["APROBADA", "RECHAZADA"]


class DevolucionGestionarRequest(BaseModel):
    """Decisión final y justificación obligatoria del vendedor (SYS-FR-032)."""

    decision: DecisionDevolucion
    observaciones: str = Field(min_length=3, max_length=3000)

    @field_validator("observaciones")
    @classmethod
    def validar_observaciones_no_vacias(cls, value: str) -> str:
        limpia = value.strip()
        if not limpia:
            raise ValueError("Las observaciones son obligatorias.")
        return limpia