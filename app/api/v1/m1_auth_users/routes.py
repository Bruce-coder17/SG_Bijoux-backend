"""Endpoints del Módulo 1: Autenticación y Usuarios (E-001 a E-010) e Inicio (SYS-FR-021)."""

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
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
from app.schemas.m1_auth_users.inicio import InicioOut, InicioUpdate
from app.services.m1_auth_users import (
    AuthenticationError,
    PasswordRecoveryError,
    authenticate_user,
    recover_user_password,
    register_client_account,
    logout_user_session,
)
from app.services.m1_auth_users.inicio_service import InicioService

router = APIRouter(tags=["Módulo 1 - Autenticación y Usuarios"])

ROLES_EDICION_INICIO = {"SUPER_ADMIN"}


def _verificar_rol_edicion_inicio(
    session_and_user: tuple[UserSession, object] = Depends(get_current_session_and_user),
):
    """Verifica que la persona autenticada tenga rol ADMIN o VENDEDOR para editar inicio."""
    _, persona = session_and_user
    rol_obj = getattr(persona, "rol", None)
    nombre_rol = str(
        getattr(rol_obj, "nombre_rol", None)
        or getattr(rol_obj, "nombre", None)
        or getattr(rol_obj, "name", None)
        or ""
    ).upper()

    if nombre_rol not in ROLES_EDICION_INICIO:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para editar la página de inicio.",
        )
    return session_and_user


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
    logout_user_session(db=db, session_record=session_record)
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


@router.get(
    "/api/v1/inicio",
    response_model=InicioOut,
    status_code=status.HTTP_200_OK,
    summary="Obtener configuración pública de inicio y destacados",
)
def get_inicio(db: Session = Depends(get_db)) -> InicioOut:
    """SYS-FR-021 | Público | Consulta textos, hero, novedades y productos destacados."""
    return InicioService(db).obtener_inicio()


@router.patch(
    "/api/v1/inicio",
    response_model=InicioOut,
    status_code=status.HTTP_200_OK,
    summary="Actualizar configuración de inicio y destacados",
    dependencies=[Depends(_verificar_rol_edicion_inicio)],
)
def patch_inicio(
    payload: InicioUpdate,
    db: Session = Depends(get_db),
) -> InicioOut:
    """SYS-FR-021 | Admin / Vendedor | Actualiza configuración y productos destacados."""
    return InicioService(db).actualizar_inicio(payload)


@router.post(
    "/api/v1/inicio/imagen",
    status_code=status.HTTP_200_OK,
    summary="Subir imagen principal del hero de inicio",
    dependencies=[Depends(_verificar_rol_edicion_inicio)],
)
async def upload_hero_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """SYS-FR-021 | Admin / Vendedor | Sube imagen del hero y retorna su URL."""
    url = await InicioService(db).subir_imagen_hero(file)
    return {"hero_imagen_url": url}