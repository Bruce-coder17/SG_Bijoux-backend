"""Endpoints del Módulo 1: Autenticación y Usuarios (E-001 a E-010)."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_session_and_user
from app.core.exceptions import ConflictError
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user_session import UserSession
from app.schemas.m1_auth_users import (
    LoginRequest,
    PasswordRecoveryRequest,
    PasswordRecoveryResponse,
    RegisterRequest,
    TokenResponse,
    UserResponse,
)
from app.services.m1_auth_users import (
    AuthenticationError,
    PasswordRecoveryError,
    authenticate_user,
    recover_user_password,
    register_client_account,
)

router = APIRouter(tags=["Módulo 1 - Autenticación y Usuarios"])


@router.post(
    "/api/v1/auth/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-001 Registrar cliente",
)
def register_client(
    data: RegisterRequest,
    db: Session = Depends(get_db),
) -> UserResponse:
    """SYS-FR-001 | Público | Registra cuenta de cliente en personas y usuario."""
    try:
        created = register_client_account(
            db=db,
            full_name=data.full_name,
            email=str(data.email),
            password=data.password,
            phone=data.phone,
            address=data.address,
        )
        return UserResponse(**created)
    except ConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=exc.message,
        ) from exc


@router.post(
    "/api/v1/auth/login",
    response_model=TokenResponse,
    status_code=status.HTTP_200_OK,
    summary="E-002 Iniciar sesión",
)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """SYS-FR-002 | Público | Autentica usuario y devuelve token JWT."""
    try:
        access_token, expires_in = authenticate_user(
            db=db,
            email=str(data.email),
            password=data.password,
        )
        return TokenResponse(
            access_token=access_token,
            expires_in=expires_in,
        )
    except AuthenticationError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=exc.message,
        ) from exc


@router.post(
    "/api/v1/auth/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="E-004 Cerrar sesión",
)
def logout(
    session_and_user: tuple[UserSession, object] = Depends(get_current_session_and_user),
    db: Session = Depends(get_db),
) -> Response:
    """SYS-FR-034 | Usuario autenticado | Revoca únicamente la sesión del token actual."""
    session_record, _ = session_and_user
    session_record.is_active = False
    session_record.revoked_at = datetime.now(timezone.utc).replace(tzinfo=None)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/api/v1/auth/password-recovery",
    response_model=PasswordRecoveryResponse,
    status_code=status.HTTP_200_OK,
    summary="E-003 Recuperar contraseña",
)
def password_recovery(
    data: PasswordRecoveryRequest,
    db: Session = Depends(get_db),
) -> PasswordRecoveryResponse:
    """SYS-FR-003 | Público | Gestionar recuperación de clave en dos pasos."""
    try:
        step, message = recover_user_password(
            db=db,
            email=str(data.email),
            recovery_code=data.recovery_code,
            new_password=data.new_password,
        )
        return PasswordRecoveryResponse(step=step, message=message)
    except PasswordRecoveryError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc