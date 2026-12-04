"""Servicio de registro, autenticación, recuperación y gestión de sesiones para SG Bijoux."""

from datetime import datetime, timedelta, timezone
import secrets
from uuid import uuid4

import jwt
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.email_service import EmailDeliveryError, send_password_recovery_email
from app.core.exceptions import ConflictError
from app.core.security import hash_password, verify_password
from app.models.m1_auth_users.user import Persona, Usuario
from app.models.m1_auth_users.user_session import UserSession
from app.repositories.m1_auth_users.user_repository import (
    create_client_user,
    create_user_session,
    get_persona_by_email,
    revoke_user_session,
    update_user_password,
)

# Almacén temporal en memoria para códigos de recuperación: {email_normalizado: (codigo, expires_at_utc)}
_RECOVERY_CODES: dict[str, tuple[str, datetime]] = {}
# Vigencia estricta de 30 minutos según regla de negocio RN-03
_RECOVERY_CODE_TTL_MINUTES = 30


class AuthenticationError(Exception):
    """Error cuando el correo, contraseña o estado de cuenta no son válidos."""


class PasswordRecoveryError(Exception):
    """Error cuando el código de recuperación es inválido o ha expirado."""


def _split_full_name(full_name: str) -> tuple[str, str]:
    """Separa un nombre completo en per_nombre y per_apellido de forma segura."""
    parts = [p for p in full_name.strip().split() if p]
    if len(parts) == 1:
        return parts[0], "Cliente"
    return parts[0], " ".join(parts[1:])


def register_client_account(
    db: Session,
    full_name: str,
    email: str,
    password: str,
    phone: str,
    address: str,
) -> dict:
    """Registra una cuenta de cliente en personas y usuario."""
    existing = get_persona_by_email(db, email)
    if existing is not None:
        raise ConflictError("El correo electrónico ya se encuentra registrado.")

    first_name, last_name = _split_full_name(full_name)
    normalized_email = email.strip().lower()
    base_username = normalized_email.split("@")[0][:45]
    hashed_str = hash_password(password)

    try:
        persona, usuario, role_name = create_client_user(
            db=db,
            per_nombre=first_name,
            per_apellido=last_name,
            per_correo=normalized_email,
            per_telefono=phone.strip().encode("utf-8")[:60],
            per_direccion=address.strip().encode("utf-8")[:60],
            user_name=base_username,
            password_p=hashed_str.encode("utf-8"),
        )
    except IntegrityError as exc:
        db.rollback()
        raise ConflictError("El correo electrónico ya se encuentra registrado.") from exc
    except SQLAlchemyError:
        db.rollback()
        raise

    return {
        "id_persona": persona.id_persona,
        "per_nombre": persona.per_nombre,
        "per_apellido": persona.per_apellido,
        "per_correo": persona.per_correo,
        "user_name": usuario.user_name,
        "rol": role_name,
    }


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> tuple[str, int]:
    """Autentica credenciales contra personas/usuario, genera JWT y guarda sesión."""
    persona: Persona | None = get_persona_by_email(db, email)
    if persona is None or persona.usuario is None:
        raise AuthenticationError("Correo electrónico o contraseña incorrectos.")

    usuario: Usuario = persona.usuario
    stored_hash = usuario.password_p.decode("utf-8", errors="ignore")

    if not verify_password(password, stored_hash):
        raise AuthenticationError("Correo electrónico o contraseña incorrectos.")

    role_name = (
        persona.rol.nombre_rol
        if persona.rol and persona.rol.nombre_rol
        else "CLIENTE"
    )

    now_utc = datetime.now(timezone.utc)
    expires_in = settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60
    expires_at_utc = now_utc + timedelta(seconds=expires_in)
    jti = str(uuid4())

    payload = {
        "sub": str(persona.id_persona),
        "role": role_name,
        "jti": jti,
        "iat": now_utc,
        "exp": expires_at_utc,
    }

    access_token = jwt.encode(
        payload,
        settings.JWT_SECRET_KEY,
        algorithm=settings.JWT_ALGORITHM,
    )

    now_naive = now_utc.replace(tzinfo=None)
    session_record = UserSession(
        user_id=persona.id_persona,
        jti=jti,
        last_activity_at=now_naive,
        expires_at=expires_at_utc.replace(tzinfo=None),
        is_active=True,
    )

    try:
        create_user_session(db, session_record)
    except SQLAlchemyError:
        db.rollback()
        raise

    return access_token, expires_in


def recover_user_password(
    db: Session,
    email: str,
    recovery_code: str | None = None,
    new_password: str | None = None,
) -> tuple[str, str]:
    """Gestiona la recuperación de contraseña en dos pasos (E-003 / SYS-FR-003 / RN-03)."""
    normalized_email = email.strip().lower()
    now_utc = datetime.now(timezone.utc)

    # Paso 1: Solicitud y envío por correo del código de verificación
    if recovery_code is None and new_password is None:
        persona = get_persona_by_email(db, normalized_email)
        if persona is not None and persona.usuario is not None:
            code = f"{secrets.randbelow(1_000_000):06d}"
            expires_at = now_utc + timedelta(minutes=_RECOVERY_CODE_TTL_MINUTES)
            _RECOVERY_CODES[normalized_email] = (code, expires_at)

            try:
                send_password_recovery_email(
                    recipient_email=normalized_email,
                    recovery_code=code,
                    ttl_minutes=_RECOVERY_CODE_TTL_MINUTES,
                )
            except EmailDeliveryError:
                # Se limpia el código si el correo no pudo entregarse para evitar estados inconsistentes
                _RECOVERY_CODES.pop(normalized_email, None)

        # Se retorna siempre el mismo mensaje para no revelar si el correo existe en la BD
        return (
            "verification_sent",
            "Si el correo está registrado, hemos enviado un código de verificación válido por 30 minutos.",
        )

    # Paso 2: Validación del código temporal (vigente y de un solo uso) y actualización de clave
    entry = _RECOVERY_CODES.get(normalized_email)
    if entry is None:
        raise PasswordRecoveryError("El código de verificación es inválido o ya fue utilizado.")

    expected_code, expires_at = entry
    if now_utc > expires_at:
        # Se elimina el código vencido para obligar a solicitar uno nuevo
        _RECOVERY_CODES.pop(normalized_email, None)
        raise PasswordRecoveryError("El código de verificación ha expirado. Solicita uno nuevo.")

    provided_code = (recovery_code or "").strip()
    if not secrets.compare_digest(provided_code, expected_code):
        raise PasswordRecoveryError("El código de verificación es inválido.")

    persona = get_persona_by_email(db, normalized_email)
    if persona is None or persona.usuario is None:
        _RECOVERY_CODES.pop(normalized_email, None)
        raise PasswordRecoveryError("No fue posible completar la recuperación para este correo.")

    assert new_password is not None  # Ya validado por el esquema PasswordRecoveryRequest
    new_hash_str = hash_password(new_password)

    try:
        update_user_password(
            db=db,
            usuario=persona.usuario,
            new_password_hash=new_hash_str.encode("utf-8"),
        )
    except SQLAlchemyError:
        db.rollback()
        raise

    # Se elimina el código al completarse el cambio para garantizar que sea de un único uso
    _RECOVERY_CODES.pop(normalized_email, None)
    return (
        "password_updated",
        "La contraseña se ha actualizado correctamente.",
    )


def logout_user_session(db: Session, session_record: UserSession) -> None:
    """SYS-FR-034 | Cierra la sesión activa asociada al JWT actual."""
    revoke_user_session(db=db, session_record=session_record)