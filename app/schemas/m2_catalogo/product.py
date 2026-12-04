import re
from datetime import datetime
from decimal import Decimal
from pydantic import BaseModel, ConfigDict, Field, field_validator


SKU_PATTERN = re.compile(r"^[A-Za-z0-9\-_]+$")


class ProductCreate(BaseModel):
    sku: str = Field(min_length=2, max_length=50)
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    price: Decimal = Field(gt=Decimal("0"), max_digits=12, decimal_places=2)
    cost: Decimal | None = Field(default=None, ge=Decimal("0"), max_digits=12, decimal_places=2)
    stock: int = Field(default=0, ge=0)
    category_id: int = Field(gt=0)
    line: str | None = Field(default=None, max_length=80)
    color: str | None = Field(default=None, max_length=45)
    size: str | None = Field(default=None, max_length=45)
    image_url: str | None = Field(default=None, max_length=500)

    @field_validator("sku")
    @classmethod
    def validate_sku(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if not cleaned or not SKU_PATTERN.match(cleaned):
            raise ValueError(
                "El codigo del producto es obligatorio y debe ser alfanumerico."
            )
        return cleaned

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El nombre del producto es obligatorio.")
        return cleaned

    @field_validator("description", "line", "color", "size", "image_url")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None


class ProductUpdate(BaseModel):
    sku: str | None = Field(default=None, min_length=2, max_length=50)
    name: str | None = Field(default=None, min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=1000)
    price: Decimal | None = Field(default=None, gt=Decimal("0"), max_digits=12, decimal_places=2)
    cost: Decimal | None = Field(default=None, ge=Decimal("0"), max_digits=12, decimal_places=2)
    stock: int | None = Field(default=None, ge=0)
    category_id: int | None = Field(default=None, gt=0)
    line: str | None = Field(default=None, max_length=80)
    color: str | None = Field(default=None, max_length=45)
    size: str | None = Field(default=None, max_length=45)
    image_url: str | None = Field(default=None, max_length=500)
    is_active: bool | None = Field(default=None)

    @field_validator("sku")
    @classmethod
    def validate_sku(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip().upper()
        if not cleaned or not SKU_PATTERN.match(cleaned):
            raise ValueError(
                "El codigo del producto no puede estar vacio y debe ser alfanumerico."
            )
        return cleaned

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El nombre del producto no puede estar vacio.")
        return cleaned

    @field_validator("description", "line", "color", "size", "image_url")
    @classmethod
    def validate_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        cleaned = value.strip()
        return cleaned if cleaned else None


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sku: str
    name: str
    description: str | None
    price: Decimal
    cost: Decimal | None
    stock: int
    category_id: int
    category_name: str | None = None
    line: str | None
    color: str | None
    size: str | None
    image_url: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime