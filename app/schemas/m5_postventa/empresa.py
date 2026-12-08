from typing import Any
from pydantic import BaseModel, Field


class SobreNosotrosPayload(BaseModel):
    titulo: str = Field(..., min_length=1)
    descripcion: str = Field(..., min_length=1)
    historia: str = Field(..., min_length=1)
    stat1Numero: str = ""
    stat1Etiqueta: str = ""
    stat2Numero: str = ""
    stat2Etiqueta: str = ""
    stat3Numero: str = ""
    stat3Etiqueta: str = ""
    mision: str = Field(..., min_length=1)
    vision: str = Field(..., min_length=1)
    valores: str = Field(..., min_length=1)


class EmpresaOut(BaseModel):
    sobreNosotros: dict[str, Any]
    footer: dict[str, Any] = Field(default_factory=dict)


class EmpresaUpdate(BaseModel):
    sobreNosotros: SobreNosotrosPayload | None = None
    footer: dict[str, Any] | None = None