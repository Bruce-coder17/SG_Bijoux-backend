from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Table, Text, func
from sqlalchemy.orm import relationship

from app.infrastructure.database.base import Base

inicio_productos_destacados = Table(
    "inicio_productos_destacados",
    Base.metadata,
    Column(
        "inicio_id",
        Integer,
        ForeignKey("inicio_config.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "producto_id",
        Integer,
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    ),
)


class InicioConfig(Base):
    __tablename__ = "inicio_config"

    id = Column(Integer, primary_key=True, index=True)
    badge_texto = Column(String(120), nullable=False, default="Nueva Colección 2026")
    hero_titulo = Column(String(200), nullable=False)
    hero_subtitulo = Column(Text, nullable=False)
    hero_imagen_url = Column(String(500), nullable=True)
    precio_desde = Column(String(60), nullable=False, default="$5000")
    novedades_titulo = Column(String(200), nullable=False)
    novedades_descripcion = Column(Text, nullable=False)
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Cambia "Producto" por el nombre exacto de tu clase en m2_catalogo (ej. "Product")
    productos_destacados = relationship(
        "Product",
        secondary=inicio_productos_destacados,
        lazy="selectin",
    )