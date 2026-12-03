"""Repositorio de acceso a datos para personas, usuarios, roles y sesiones."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.m1_auth_users.user import Persona, Rol, Usuario
from app.models.m1_auth_users.user_session import UserSession

from datetime import datetime, timezone

def get_persona_by_email(db: Session, email: str) -> Persona | None:
    """Busca una persona por correo normalizado en minúsculas."""
    normalized_email = email.strip().lower()
    return db.scalar(select(Persona).where(Persona.per_correo == normalized_email))


def get_persona_by_id(db: Session, persona_id: int) -> Persona | None:
    """Busca una persona por su id_persona."""
    return db.scalar(select(Persona).where(Persona.id_persona == persona_id))


def get_or_create_cliente_rol(db: Session) -> Rol:
    """Obtiene el rol CLIENTE o lo crea si no existe en la tabla rol."""
    rol = db.scalar(select(Rol).where(Rol.nombre_rol == "CLIENTE"))
    if rol is None:
        rol = Rol(nombre_rol="CLIENTE")
        db.add(rol)
        db.flush()
    return rol


def create_client_user(
    db: Session,
    per_nombre: str,
    per_apellido: str,
    per_correo: str,
    per_telefono: bytes,
    per_direccion: bytes,
    user_name: str,
    password_p: bytes,
) -> tuple[Persona, Usuario, str]:
    """Crea un registro en personas y otro en usuario con rol CLIENTE."""
    rol_cliente = get_or_create_cliente_rol(db)

    persona = Persona(
        per_nombre=per_nombre.strip()[:60],
        per_apellido=(per_apellido.strip() or "Cliente")[:60],
        per_telefono=per_telefono[:60],
        per_direccion=per_direccion[:60],
        per_correo=per_correo.strip().lower()[:60],
        ROL_id_rol=rol_cliente.id_rol,
    )
    db.add(persona)
    db.flush()

    usuario = Usuario(
        Personas_id_persona=persona.id_persona,
        user_name=user_name.strip()[:45] or "cliente",
        password_p=password_p[:255],
    )
    db.add(usuario)
    db.commit()
    db.refresh(persona)
    db.refresh(usuario)

    role_name = rol_cliente.nombre_rol or "CLIENTE"
    return persona, usuario, role_name

def update_user_password(
    db: Session,
    usuario: Usuario,
    new_password_hash: bytes,
) -> Usuario:
    """Actualiza el hash de contraseña (en bytes) de un registro de Usuario."""
    usuario.password_p = new_password_hash[:255]
    db.add(usuario)
    db.commit()
    db.refresh(usuario)
    return usuario

def create_user_session(db: Session, session_record: UserSession) -> UserSession:
    """Guarda un registro de sesión activa en MySQL."""
    db.add(session_record)
    db.commit()
    db.refresh(session_record)
    return session_record


def get_session_by_jti_and_user(
    db: Session,
    jti: str,
    user_id: int,
) -> UserSession | None:
    """Obtiene una sesión específica por jti y user_id."""
    return db.scalar(
        select(UserSession).where(
            UserSession.jti == jti,
            UserSession.user_id == user_id,
        )
    )

def revoke_user_session(db: Session, session_record: UserSession) -> UserSession:
    """SYS-FR-034 | Marca la sesión del token actual como inactiva y registra revocación."""
    session_record.is_active = False
    session_record.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.add(session_record)
    db.commit()
    db.refresh(session_record)
    return session_record