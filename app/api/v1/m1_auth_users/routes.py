"""Endpoints del Módulo 1: Autenticación y Usuarios (E-001 a E-010), Inicio (SYS-FR-021) y Perfil (SYS-FR-004)."""

from typing import Optional

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_session_and_user
from app.core.exceptions import ConflictError
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona, Rol, Usuario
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
    logout_user_session,
    recover_user_password,
    register_client_account,
)
from app.services.m1_auth_users import auth_service as _auth_service
from app.services.m1_auth_users.inicio_service import InicioService

router = APIRouter(tags=["Módulo 1 - Autenticación y Usuarios"])

ROLES_EDICION_INICIO = {"SUPER_ADMIN"}


class PerfilMeResponse(BaseModel):
    id_persona: int
    per_nombre: str
    per_apellido: str
    per_correo: str
    per_telefono: str
    per_direccion: str
    rol: str


class PerfilMeUpdateRequest(BaseModel):
    per_nombre: Optional[str] = Field(default=None, min_length=1, max_length=60)
    per_apellido: Optional[str] = Field(default=None, min_length=1, max_length=60)
    per_correo: Optional[EmailStr] = None
    per_telefono: Optional[str] = Field(default=None, min_length=5, max_length=60)
    per_direccion: Optional[str] = Field(default=None, min_length=3, max_length=60)
    current_password: Optional[str] = Field(default=None, min_length=1)
    new_password: Optional[str] = Field(default=None, min_length=6, max_length=128)


def _verificar_rol_edicion_inicio(
    session_and_user: tuple[UserSession, object] = Depends(get_current_session_and_user),
):
    """Verifica que la persona autenticada tenga rol SUPER_ADMIN para editar inicio."""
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


def _obtener_nombre_rol(persona: Persona, db: Session) -> str:
    rol_obj = getattr(persona, "rol", None)
    nombre_rol = getattr(rol_obj, "nombre_rol", None)
    if not nombre_rol and getattr(persona, "ROL_id_rol", None):
        rol_db = db.get(Rol, persona.ROL_id_rol)
        nombre_rol = rol_db.nombre_rol if rol_db else ""
    return str(nombre_rol or "").strip().upper()


def _es_cliente(persona: Persona, db: Session) -> bool:
    return _obtener_nombre_rol(persona, db) == "CLIENTE"


def _decodificar_binario(valor: bytes | bytearray | str | None) -> str:
    if isinstance(valor, (bytes, bytearray)):
        return valor.decode("utf-8", errors="ignore")
    return str(valor or "")


def _serializar_perfil(persona: Persona, db: Session) -> PerfilMeResponse:
    nombre_rol = _obtener_nombre_rol(persona, db) or "CLIENTE"
    return PerfilMeResponse(
        id_persona=persona.id_persona,
        per_nombre=persona.per_nombre,
        per_apellido=persona.per_apellido,
        per_correo=persona.per_correo,
        per_telefono=_decodificar_binario(persona.per_telefono),
        per_direccion=_decodificar_binario(persona.per_direccion),
        rol=nombre_rol,
    )


def _resolver_funciones_password():
    """Obtiene los helpers de verificación y hash de contraseña definidos en auth_service."""
    verificador = (
        getattr(_auth_service, "verify_password", None)
        or getattr(_auth_service, "_verify_password", None)
        or getattr(_auth_service, "verificar_password", None)
    )
    hasheador = (
        getattr(_auth_service, "hash_password", None)
        or getattr(_auth_service, "_hash_password", None)
        or getattr(_auth_service, "hashear_password", None)
    )
    if not callable(verificador) or not callable(hasheador):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No se encontraron funciones de gestión de contraseña en auth_service.",
        )
    return verificador, hasheador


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


@router.get(
    "/api/v1/users/me",
    response_model=PerfilMeResponse,
    status_code=status.HTTP_200_OK,
    summary="SYS-FR-004 Consultar perfil propio del cliente",
)
def obtener_mi_perfil(
    session_and_user: tuple[UserSession, Persona] = Depends(get_current_session_and_user),
    db: Session = Depends(get_db),
) -> PerfilMeResponse:
    """SYS-FR-004 | Cliente | Consulta el perfil del cliente autenticado."""
    _, persona = session_and_user
    if not _es_cliente(persona, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo los clientes pueden consultar y editar su perfil aquí.",
        )
    return _serializar_perfil(persona, db)


@router.patch(
    "/api/v1/users/me",
    response_model=PerfilMeResponse,
    status_code=status.HTTP_200_OK,
    summary="SYS-FR-004 Actualizar perfil propio del cliente",
)
def actualizar_mi_perfil(
    payload: PerfilMeUpdateRequest,
    session_and_user: tuple[UserSession, Persona] = Depends(get_current_session_and_user),
    db: Session = Depends(get_db),
) -> PerfilMeResponse:
    """SYS-FR-004 | Cliente | Actualiza datos propios; exige contraseña actual si cambia clave."""
    _, persona = session_and_user
    if not _es_cliente(persona, db):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo los clientes pueden actualizar su perfil aquí.",
        )

    if payload.new_password and not payload.current_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes ingresar tu contraseña actual para cambiarla.",
        )

    if payload.per_correo is not None:
        correo_limpio = str(payload.per_correo).strip().lower()
        duplicado = db.execute(
            select(Persona).where(
                Persona.per_correo == correo_limpio,
                Persona.id_persona != persona.id_persona,
            )
        ).scalar_one_or_none()
        if duplicado:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El correo electrónico ya está registrado por otro usuario.",
            )
        persona.per_correo = correo_limpio

    if payload.per_nombre is not None:
        persona.per_nombre = payload.per_nombre.strip()
    if payload.per_apellido is not None:
        persona.per_apellido = payload.per_apellido.strip()
    if payload.per_telefono is not None:
        persona.per_telefono = payload.per_telefono.strip().encode("utf-8")
    if payload.per_direccion is not None:
        persona.per_direccion = payload.per_direccion.strip().encode("utf-8")

    if payload.new_password:
        usuario = db.get(Usuario, persona.id_persona)
        if not usuario:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No se encontró la cuenta de usuario asociada.",
            )

        verificador, hasheador = _resolver_funciones_password()
        clave_actual_hash = _decodificar_binario(usuario.password_p)

        if not verificador(payload.current_password, clave_actual_hash):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La contraseña actual no es correcta.",
            )

        nuevo_hash = hasheador(payload.new_password)
        usuario.password_p = (
            nuevo_hash.encode("utf-8") if isinstance(nuevo_hash, str) else nuevo_hash
        )

    db.commit()
    db.refresh(persona)
    return _serializar_perfil(persona, db)