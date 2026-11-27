"""Dependencias de autenticación JWT, control de sesión y roles para SG Bijoux."""

from collections.abc import Callable
from datetime import datetime, timedelta, timezone

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona
from app.models.m1_auth_users.user_session import UserSession

bearer_scheme = HTTPBearer(auto_error=False)


def _unauthorized_exception(
    detail: str = "No autorizado. Inicia sesión nuevamente.",
) -> HTTPException:
    """Construye la respuesta estándar HTTP 401 con cabecera WWW-Authenticate."""
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def decode_token_payload(token: str) -> dict:
    """Decodifica y valida firma, expiración y claims obligatorios del JWT."""
    try:
        return jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": ["sub", "jti", "iat", "exp"]},
        )
    except jwt.InvalidTokenError as exc:
        raise _unauthorized_exception("Token inválido o expirado.") from exc


def get_current_session_and_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> tuple[UserSession, Persona]:
    """Valida token, sesión en MySQL, expiración absoluta e inactividad de 30 minutos."""
    if credentials is None or not credentials.credentials:
        raise _unauthorized_exception()

    payload = decode_token_payload(credentials.credentials)

    try:
        user_id = int(payload["sub"])
        jti = str(payload["jti"])
    except (ValueError, KeyError, TypeError) as exc:
        raise _unauthorized_exception() from exc

    row = db.execute(
        select(UserSession, Persona)
        .join(Persona, Persona.id_persona == UserSession.user_id)
        .where(
            UserSession.jti == jti,
            UserSession.user_id == user_id,
        )
    ).first()

    if row is None:
        raise _unauthorized_exception()

    session_record, persona = row

    if not session_record.is_active or session_record.revoked_at is not None:
        raise _unauthorized_exception()

    now_naive = datetime.now(timezone.utc).replace(tzinfo=None)

    # Verificar duración máxima absoluta del token (120 min)
    if now_naive >= session_record.expires_at:
        session_record.is_active = False
        session_record.revoked_at = now_naive
        db.commit()
        raise _unauthorized_exception("La sesión ha expirado.")

    # Verificar inactividad máxima (30 min)
    inactivity_limit = timedelta(minutes=settings.SESSION_INACTIVITY_MINUTES)
    if now_naive - session_record.last_activity_at >= inactivity_limit:
        session_record.is_active = False
        session_record.revoked_at = now_naive
        db.commit()
        raise _unauthorized_exception("Sesión cerrada por inactividad.")

    # Actualizar última actividad como máximo cada 5 minutos para no saturar MySQL
    if now_naive - session_record.last_activity_at >= timedelta(minutes=5):
        session_record.last_activity_at = now_naive
        db.commit()

    return session_record, persona


def get_current_user(
    session_and_user: tuple[UserSession, Persona] = Depends(get_current_session_and_user),
) -> Persona:
    """Devuelve únicamente la persona autenticada."""
    _, persona = session_and_user
    return persona


def require_roles(*allowed_roles: str) -> Callable:
    """Restringe el acceso a endpoints según los nombres de rol permitidos."""

    def role_checker(current_user: Persona = Depends(get_current_user)) -> Persona:
        role_name = (
            current_user.rol.nombre_rol
            if current_user.rol and current_user.rol.nombre_rol
            else ""
        )
        if role_name not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tienes permisos para acceder a este recurso.",
            )
        return current_user

    return role_checker