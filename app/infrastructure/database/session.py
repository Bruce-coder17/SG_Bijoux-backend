"""Gestión de sesiones de base de datos por petición HTTP."""

from collections.abc import Generator
from sqlalchemy.orm import Session, sessionmaker
from app.infrastructure.database.connection import engine

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


def get_db() -> Generator[Session, None, None]:
    """Provee una sesión de SQLAlchemy por solicitud y garantiza su cierre al finalizar."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()