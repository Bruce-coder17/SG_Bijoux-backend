"""Exporta funciones de repositorio del Módulo 1."""

from app.repositories.m1_auth_users.user_repository import (
    create_client_user,
    create_user_session,
    get_or_create_cliente_rol,
    get_persona_by_email,
    get_persona_by_id,
    get_session_by_jti_and_user,
    revoke_user_session,
    update_user_password,
)

__all__ = [
    "create_client_user",
    "create_user_session",
    "get_or_create_cliente_rol",
    "get_persona_by_email",
    "get_persona_by_id",
    "get_session_by_jti_and_user",
    "revoke_user_session",
    "update_user_password",
]