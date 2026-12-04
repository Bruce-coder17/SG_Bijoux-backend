# Servicio de reglas de negocio para gestión de usuarios en SG Bijoux
from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import update, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from datetime import datetime, timedelta, timezone
import uuid

from app.core.security import hash_password
from app.models.m1_auth_users.user import Persona, Rol, Usuario
from app.models.m1_auth_users.user_session import UserSession
from app.repositories.m6_usuarios.user_repository import UserRepository
from app.schemas.m6_usuarios.user import UserCreate, UserStatusUpdate, UserUpdate


def _utc_now_naive() -> datetime:
    """Retorna fecha y hora actual en UTC sin tzinfo para columnas DATETIME de MySQL."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _to_bytes(value: Any, default: bytes = b"") -> bytes:
    """Convierte cadenas o bytes a bytes para columnas LargeBinary de MySQL."""
    if value is None:
        return default
    if isinstance(value, bytes):
        return value
    return str(value).strip().encode("utf-8")


class UserServiceError(Exception):
    """Error base de lógica de negocio en gestión de usuarios."""
    pass


class UserNotFoundError(UserServiceError):
    """Error cuando no se encuentra el usuario o persona solicitada."""
    pass


class UserAlreadyExistsError(UserServiceError):
    """Error cuando ya existe un registro con el mismo correo o usuario."""
    pass


class UserService:
    @staticmethod
    def _has_active_session(db: Session, persona_id: int) -> bool:
        """Verifica si la persona tiene al menos una sesión activa en user_sessions."""
        stmt = (
            select(UserSession.id)
            .where(
                UserSession.user_id == persona_id,
                UserSession.is_active.is_(True),
            )
            .limit(1)
        )
        return db.scalar(stmt) is not None

    @staticmethod
    def _serialize_user(
        db: Session,
        usuario: Usuario,
        persona: Persona,
        rol: Optional[Rol],
    ) -> dict[str, Any]:
        """Construye la respuesta pública del usuario sin exponer password_p."""
        return {
            "id_usuario": usuario.Personas_id_persona,
            "id_persona": persona.id_persona,
            "user_name": usuario.user_name,
            "per_nombre": persona.per_nombre,
            "per_apellido": persona.per_apellido,
            "per_correo": persona.per_correo,
            "role_name": (rol.nombre_rol if rol else "CLIENTE").upper(),
            "is_active": UserService._has_active_session(db, persona.id_persona),
            "created_at": None,
            "updated_at": None,
        }

    @staticmethod
    def create_user(db: Session, data: UserCreate) -> dict[str, Any]:
        """Crea persona y usuario validando duplicados y hasheando clave con Argon2."""
        email = str(data.per_correo).strip().lower()
        username = data.user_name.strip()

        # Evita duplicados por correo electrónico o nombre de usuario
        if UserRepository.get_persona_by_email(db, email):
            raise UserAlreadyExistsError("Ya existe un usuario registrado con ese correo.")
        if UserRepository.get_usuario_by_username(db, username):
            raise UserAlreadyExistsError("Ya existe un usuario con ese nombre de usuario.")

        # Normaliza el rol y bloquea creación de SUPER_ADMIN desde este módulo
        normalized_role = data.role_name.strip().upper()
        if normalized_role == "SUPER_ADMIN":
            raise UserServiceError("El SUPER_ADMIN no se puede crear desde este módulo.")

        # Obtiene el rol en BD; si aún no está registrado, lo crea automáticamente
        rol = UserRepository.get_rol_by_name(db, normalized_role)
        if rol is None:
            rol = Rol(nombre_rol=normalized_role)
            db.add(rol)
            db.flush()

        # Hashea la contraseña con Argon2 y la convierte a bytes para columna VARBINARY(255)
        hashed = hash_password(data.password)
        password_bytes = hashed.encode("utf-8") if isinstance(hashed, str) else hashed

        # Crea primero el registro en personas para obtener id_persona
        persona = Persona(
            per_nombre=data.per_nombre.strip(),
            per_apellido=data.per_apellido.strip(),
            per_correo=email,
            per_telefono=_to_bytes(data.per_telefono, b""),
            per_direccion=_to_bytes(data.per_direccion, b""),
            ROL_id_rol=rol.id_rol,
        )

        try:
            db.add(persona)
            db.flush()

            # Crea el registro en usuario vinculado por llave foránea Personas_id_persona
            usuario = Usuario(
                Personas_id_persona=persona.id_persona,
                user_name=username,
                password_p=password_bytes,
            )
            db.add(usuario)
            db.commit()
            db.refresh(persona)
            db.refresh(usuario)
            return UserService._serialize_user(db, usuario, persona, rol)
        except IntegrityError as exc:
            db.rollback()
            raise UserAlreadyExistsError(
                "No fue posible registrar el usuario. Verifica que el correo o usuario no estén duplicados."
            ) from exc
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def get_user(db: Session, user_id: int) -> dict[str, Any]:
        """Consulta un usuario por su identificador y devuelve sus datos públicos."""
        usuario = UserRepository.get_usuario_by_id(db, user_id)
        if usuario is None:
            raise UserNotFoundError("No se encontró el usuario solicitado.")

        persona = UserRepository.get_persona_by_id(db, usuario.Personas_id_persona)
        if persona is None:
            raise UserNotFoundError("No se encontró la persona asociada al usuario.")

        rol = db.get(Rol, persona.ROL_id_rol) if persona.ROL_id_rol else None
        return UserService._serialize_user(db, usuario, persona, rol)

    @staticmethod
    def list_users(
        db: Session,
        role_name: Optional[str] = None,
        is_active: Optional[bool] = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[dict[str, Any]]:
        """Lista usuarios aplicando filtros opcionales por rol y estado."""
        rows = UserRepository.list_usuarios(
            db=db,
            role_name=role_name,
            is_active=is_active,
            skip=skip,
            limit=limit,
        )
        return [
            UserService._serialize_user(db, usuario, persona, rol)
            for usuario, persona, rol in rows
        ]

    @staticmethod
    def update_user(db: Session, user_id: int, data: UserUpdate) -> dict[str, Any]:
        """Actualiza datos permitidos sin cambiar el rol ni editar al SUPER_ADMIN."""
        usuario = UserRepository.get_usuario_by_id(db, user_id)
        if usuario is None:
            raise UserNotFoundError("No se encontró el usuario solicitado.")

        persona = UserRepository.get_persona_by_id(db, usuario.Personas_id_persona)
        if persona is None:
            raise UserNotFoundError("No se encontró la persona asociada al usuario.")

        rol = db.get(Rol, persona.ROL_id_rol) if persona.ROL_id_rol else None
        if rol and (rol.nombre_rol or "").upper() == "SUPER_ADMIN":
            raise UserServiceError("No se puede modificar el SUPER_ADMIN desde este módulo.")

        changes = data.model_dump(exclude_unset=True)

        # Valida correo único si se actualiza
        if "per_correo" in changes and changes["per_correo"] is not None:
            email = str(changes["per_correo"]).strip().lower()
            existing = UserRepository.get_persona_by_email(db, email)
            if existing is not None and existing.id_persona != persona.id_persona:
                raise UserAlreadyExistsError("Ese correo electrónico ya está registrado.")
            persona.per_correo = email

        # Valida user_name único si se actualiza
        if "user_name" in changes and changes["user_name"] is not None:
            username = str(changes["user_name"]).strip()
            existing_user = UserRepository.get_usuario_by_username(db, username)
            if (
                existing_user is not None
                and existing_user.Personas_id_persona != usuario.Personas_id_persona
            ):
                raise UserAlreadyExistsError("Ese nombre de usuario ya está en uso.")
            usuario.user_name = username

        # Actualiza el rol si se envía un rol válido distinto de SUPER_ADMIN
        if "role_name" in changes and changes["role_name"] is not None:
            nuevo_rol_nombre = str(changes["role_name"]).strip().upper()
            if nuevo_rol_nombre == "SUPER_ADMIN":
                raise UserServiceError("No se puede asignar el rol SUPER_ADMIN.")
            nuevo_rol = UserRepository.get_rol_by_name(db, nuevo_rol_nombre)
            if nuevo_rol is None:
                nuevo_rol = Rol(nombre_rol=nuevo_rol_nombre)
                db.add(nuevo_rol)
                db.flush()
            persona.ROL_id_rol = nuevo_rol.id_rol
            rol = nuevo_rol

        # Actualiza campos de texto y bytes cifrados en persona
        if "per_nombre" in changes and changes["per_nombre"] is not None:
            persona.per_nombre = changes["per_nombre"].strip()
        if "per_apellido" in changes and changes["per_apellido"] is not None:
            persona.per_apellido = changes["per_apellido"].strip()
        if "per_telefono" in changes:
            persona.per_telefono = _to_bytes(changes["per_telefono"], b"")
        if "per_direccion" in changes:
            persona.per_direccion = _to_bytes(changes["per_direccion"], b"")

        try:
            db.commit()
            db.refresh(persona)
            db.refresh(usuario)
            return UserService._serialize_user(db, usuario, persona, rol)
        except IntegrityError as exc:
            db.rollback()
            raise UserAlreadyExistsError(
                "No fue posible actualizar el usuario. Verifica que el correo no esté duplicado."
            ) from exc
        except Exception:
            db.rollback()
            raise

    @staticmethod
    def change_status(
        db: Session,
        user_id: int,
        is_active: bool,
        current_user_id: int,
    ) -> dict[str, Any]:
        """Activa o desactiva el acceso del usuario y revoca sesiones al suspender."""
        usuario = UserRepository.get_usuario_by_id(db, user_id)
        if usuario is None:
            raise UserNotFoundError("No se encontró el usuario solicitado.")

        persona = UserRepository.get_persona_by_id(db, usuario.Personas_id_persona)
        if persona is None:
            raise UserNotFoundError("No se encontró la persona asociada al usuario.")

        rol = db.get(Rol, persona.ROL_id_rol) if persona.ROL_id_rol else None
        if rol and (rol.nombre_rol or "").upper() == "SUPER_ADMIN":
            raise UserServiceError("No se puede cambiar el estado del SUPER_ADMIN.")

        if usuario.Personas_id_persona == current_user_id and not is_active:
            raise UserServiceError("No puedes desactivar tu propia cuenta.")

        now = _utc_now_naive()

        if not is_active:
            # Al suspender, revoca todas las sesiones activas en user_sessions
            db.execute(
                update(UserSession)
                .where(
                    UserSession.user_id == persona.id_persona,
                    UserSession.is_active.is_(True),
                )
                .values(
                    is_active=False,
                    revoked_at=now,
                    last_activity_at=now,
                )
            )
        else:
            # Al activar, si no tiene sesión activa, reactiva la última o crea una con jti y expires_at
            if not UserService._has_active_session(db, persona.id_persona):
                ultima_sesion = db.scalar(
                    select(UserSession)
                    .where(UserSession.user_id == persona.id_persona)
                    .order_by(UserSession.id.desc())
                    .limit(1)
                )
                if ultima_sesion is not None:
                    ultima_sesion.is_active = True
                    ultima_sesion.revoked_at = None
                    ultima_sesion.last_activity_at = now
                    if ultima_sesion.expires_at is None or ultima_sesion.expires_at <= now:
                        ultima_sesion.expires_at = now + timedelta(days=7)
                else:
                    sesion_activa = UserSession(
                        user_id=persona.id_persona,
                        jti=str(uuid.uuid4()),
                        is_active=True,
                        created_at=now,
                        last_activity_at=now,
                        expires_at=now + timedelta(days=7),
                    )
                    db.add(sesion_activa)
        try:
            db.commit()
            db.refresh(usuario)
            return UserService._serialize_user(db, usuario, persona, rol)
        except Exception:
            db.rollback()
            raise