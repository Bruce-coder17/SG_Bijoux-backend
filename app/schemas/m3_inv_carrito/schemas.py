"""Schemas Pydantic para Inventario, Carrito, Pedidos y Envío."""

from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field


class InventoryItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    price: Decimal
    stock: int
    category_id: int
    image_url: str | None = None
    is_active: bool
    available: bool


class CartItemAddRequest(BaseModel):
    product_id: int = Field(..., gt=0)
    quantity: int = Field(default=1, ge=1)


class CartItemUpdateRequest(BaseModel):
    quantity: int | None = Field(default=None, ge=1)
    selected: bool | None = None


class CartItemResponse(BaseModel):
    id: int
    product_id: int
    sku: str
    name: str
    unit_price: Decimal
    image_url: str | None = None
    stock_available: int
    is_product_active: bool
    quantity: int
    selected: bool
    line_subtotal: Decimal


class CartResponse(BaseModel):
    items: list[CartItemResponse]
    total_units: int
    selected_items_count: int
    selected_units: int
    subtotal_selected: Decimal


class OrderItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    product_id: int
    product_name: str
    unit_price: Decimal
    quantity: int
    line_total: Decimal


class OrderShippingUpsertRequest(BaseModel):
    recipient_name: str = Field(..., min_length=2, max_length=120)
    phone: str = Field(..., min_length=5, max_length=40)
    city: str = Field(..., min_length=2, max_length=80)
    address: str = Field(..., min_length=4, max_length=220)
    notes: str | None = Field(default=None, max_length=500)
    shipping_cost: Decimal = Field(default=Decimal("0.00"), ge=Decimal("0.00"))


class OrderShippingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    order_id: int
    recipient_name: str
    phone: str
    city: str
    address: str
    notes: str | None = None
    shipping_cost: Decimal
    status: str


class OrderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    status: str
    subtotal: Decimal
    shipping_cost: Decimal
    total: Decimal
    items: list[OrderItemResponse]
    shipping: OrderShippingResponse | None = None