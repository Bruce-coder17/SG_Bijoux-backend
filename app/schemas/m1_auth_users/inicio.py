from typing import List, Optional
from pydantic import BaseModel, ConfigDict


class ProductoDestacadoOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    price: float
    image_url: Optional[str] = None


class InicioUpdate(BaseModel):
    badge_texto: Optional[str] = None
    hero_titulo: str
    hero_subtitulo: str
    hero_imagen_url: Optional[str] = None
    precio_desde: Optional[str] = None
    novedades_titulo: str
    novedades_descripcion: Optional[str] = None
    productos_destacados_ids: List[int] = []


class InicioOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    badge_texto: str
    hero_titulo: str
    hero_subtitulo: str
    hero_imagen_url: Optional[str] = None
    precio_desde: str
    novedades_titulo: str
    novedades_descripcion: str
    productos_destacados: List[ProductoDestacadoOut] = []