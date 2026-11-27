# Repositorio de acceso a datos para usuarios y perfiles en SG Bijoux[cite: 6]
from typing import Optional
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.m1_auth_users.user import Persona, Rol, Usuario
from app.models.m1_auth_users.user_session import UserSession


class UserRepository:
    @staticmethod
    def get_usuario_by_id(db: Session, user_id: int) -> Optional[Usuario]:
        """Obtiene un usuario por su PK compartida Personas_id_persona."""
        return db.scalar(
            select(Usuario).where(Usuario.Personas_id_persona == user_id)
        )

    @staticmethod
    def get_persona_by_id(db: Session, persona_id: int) -> Optional[Persona]:
        """Obtiene el registro de persona por id_persona."""
        return db.scalar(
            select(Persona).where(Persona.id_persona == persona_id)
        )

    @staticmethod
    def get_persona_by_email(db: Session, email: str) -> Optional[Persona]:
        """Busca una persona por correo para prevenir duplicados."""
        return db.scalar(
            select(Persona).where(Persona.per_correo == email)
        )

    @staticmethod
    def get_usuario_by_username(db: Session, username: str) -> Optional[Usuario]:
        """Busca un usuario por su user_name."""
        return db.scalar(
            select(Usuario).where(Usuario.user_name == username)
        )

    @staticmethod
    def get_rol_by_name(db: Session, role_name: str) -> Optional[Rol]:
        """Busca un rol por nombre sin importar mayúsculas/minúsculas."""
        return db.scalar(
            select(Rol).where(Rol.nombre_rol.ilike(role_name.strip()))
        )

    @staticmethod
    def list_usuarios(
        db: Session,
        role_name: Optional[str] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[tuple[Usuario, Persona, Optional[Rol]]]:
        """Lista usuarios con filtros opcionales por rol y estado de sesión activa."""
        stmt = (
            select(Usuario, Persona, Rol)
            .join(Persona, Usuario.Personas_id_persona == Persona.id_persona)
            .outerjoin(Rol, Persona.ROL_id_rol == Rol.id_rol)
        )

        if role_name is not None:
            stmt = stmt.where(Rol.nombre_rol.ilike(role_name.strip()))

        if is_active is not None:
            # Filtra por existencia de sesión activa en user_sessions
            stmt = stmt.outerjoin(
                UserSession,
                (UserSession.user_id == Persona.id_persona)
                & (UserSession.is_active.is_(True)),
            )
            if is_active:
                stmt = stmt.where(UserSession.id.is_not(None))
            else:
                stmt = stmt.where(UserSession.id.is_(None))

        stmt = (
            stmt.distinct()
            .order_by(Usuario.Personas_id_persona.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(db.execute(stmt).all())