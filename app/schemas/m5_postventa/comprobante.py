from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class ComprobanteCreate(BaseModel):
    venta_id: int
    metodo_pago: str


class ComprobanteResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    numero_comprobante: str
    venta_id: int
    cliente_id: int
    total_pagado: Decimal
    metodo_pago: str
    estado: str
    fecha_emision: datetime