from datetime import datetime
from enum import Enum
from pydantic import BaseModel, ConfigDict, Field


class TipoPqrsEnum(str, Enum):
    PETICION = "PETICION"
    QUEJA = "QUEJA"
    RECLAMO = "RECLAMO"
    SUGERENCIA = "SUGERENCIA"


class PqrsCreate(BaseModel):
    tipo: TipoPqrsEnum
    asunto: str = Field(..., min_length=3, max_length=150)
    descripcion: str = Field(..., min_length=5)
    pedido_id: int | None = Field(default=None, gt=0)


class PqrsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    cliente_id: int
    tipo: TipoPqrsEnum
    asunto: str
    descripcion: str
    pedido_id: int | None = None
    estado: str
    creado_en: datetime