"""Clase base declarativa de SQLAlchemy para todos los modelos ORM de SG Bijoux."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Todos los modelos ORM heredan de Base para registrar sus tablas en Base.metadata."""

    pass