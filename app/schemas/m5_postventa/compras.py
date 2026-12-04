from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict


class CompraItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class CompraHistorialResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    numero_comprobante: str
    status: str
    subtotal: Decimal
    shipping_cost: Decimal
    total: Decimal
    created_at: datetime
    shipping_status: str | None = None
    items: list[CompraItemResponse] = []