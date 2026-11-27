"""Configuración del motor de conexión SQLAlchemy hacia MySQL."""

from sqlalchemy import create_engine
from app.core.config import settings


def build_engine():
    """Crea el engine con pool_pre_ping para detectar conexiones cerradas en MySQL."""
    return create_engine(
        settings.DATABASE_URL,
        pool_pre_ping=True,
        pool_size=5,
        max_overflow=10,
        pool_recycle=1800,
    )


engine = build_engine()