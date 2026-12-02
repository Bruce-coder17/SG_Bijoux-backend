from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field, field_validator


class CatalogFilterCreate(BaseModel):
    key: str = Field(min_length=2, max_length=60)
    label: str = Field(min_length=2, max_length=100)
    filter_type: str = Field(min_length=2, max_length=40)
    options: list[str] | dict[str, object] | None = Field(default=None)
    is_active: bool = Field(default=True)
    sort_order: int = Field(default=0, ge=0)

    @field_validator("key")
    @classmethod
    def validate_key(cls, value: str) -> str:
        cleaned = value.strip().lower().replace(" ", "_")
        if not cleaned:
            raise ValueError("La clave del filtro es obligatoria.")
        return cleaned

    @field_validator("label", "filter_type")
    @classmethod
    def validate_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("El campo no puede estar vacio.")
        return cleaned


class CatalogFilterResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    key: str
    label: str
    filter_type: str
    options: list[str] | dict[str, object] | None
    is_active: bool
    sort_order: int
    created_at: datetime
    updated_at: datetime