"""Modelos ORM alineados con las tablas rol, personas y usuario de sg_bijoux."""

from datetime import datetime, timezone

from sqlalchemy import ForeignKey, Integer, LargeBinary, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.infrastructure.database.base import Base


def utc_now_naive() -> datetime:
    """Obtiene fecha y hora UTC sin zona horaria para columnas DATETIME de MySQL."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Rol(Base):
    """Tabla rol en MySQL."""

    __tablename__ = "rol"

    id_rol: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    nombre_rol: Mapped[str | None] = mapped_column(String(60), nullable=True)

    personas = relationship("Persona", back_populates="rol")


class Persona(Base):
    """Tabla personas en MySQL."""

    __tablename__ = "personas"

    id_persona: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    per_nombre: Mapped[str] = mapped_column(String(60), nullable=False)
    per_apellido: Mapped[str] = mapped_column(String(60), nullable=False)
    per_telefono: Mapped[bytes] = mapped_column(LargeBinary(60), nullable=False)
    per_direccion: Mapped[bytes] = mapped_column(LargeBinary(60), nullable=False)
    per_correo: Mapped[str] = mapped_column(String(60), nullable=False, unique=True)
    ROL_id_rol: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("rol.id_rol"),
        nullable=False,
    )

    rol = relationship("Rol", back_populates="personas")
    usuario = relationship(
        "Usuario",
        back_populates="persona",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )
    sessions = relationship(
        "UserSession",
        back_populates="user",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class Usuario(Base):
    """Tabla usuario en MySQL (PK compartida con personas.id_persona)."""

    __tablename__ = "usuario"

    # Llave primaria y foránea hacia personas.id_persona  
    Personas_id_persona: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("personas.id_persona", ondelete="CASCADE", onupdate="CASCADE"),
        primary_key=True,
    )
    user_name: Mapped[str] = mapped_column(String(45), nullable=False)
    password_p: Mapped[bytes] = mapped_column(LargeBinary(255), nullable=False)

    persona = relationship("Persona", back_populates="usuario")

    @property
    def id_usuario(self) -> int:
        """Alias de conveniencia hacia la clave primaria compartida."""
        return self.Personas_id_persona