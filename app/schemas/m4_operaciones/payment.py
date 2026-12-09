"""Esquemas Pydantic del Módulo 4: pagos."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.domain.enums import PaymentMethod, PaymentStatus


class PaymentOut(BaseModel):
    """Pago tal como lo devuelve la API (sin exponer rutas del servidor)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    method: PaymentMethod
    reference: str | None
    has_proof: bool
    amount: Decimal
    status: PaymentStatus
    updated_at: datetime