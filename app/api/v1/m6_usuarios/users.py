# Endpoints REST de gestión de usuarios para SG Bijoux
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona, Rol
from app.schemas.m6_usuarios.user import UserCreate, UserResponse, UserStatusUpdate, UserUpdate
from app.services.m6_usuarios.user_service import (
    UserAlreadyExistsError,
    UserNotFoundError,
    UserService,
    UserServiceError,
)

from pydantic import BaseModel, EmailStr, Field

# Router de gestión de usuarios expuesto bajo /api/v1/users
router = APIRouter(
    prefix="/api/v1/users",
    tags=["Módulo 6 - Gestión de usuarios"],
)


def require_user_manager(
    current_user: Persona = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Persona:
    """Valida que la persona autenticada tenga rol SUPER_ADMIN o ADMIN."""
    # Obtiene el rol asociado a la persona autenticada desde la tabla rol
    rol = db.get(Rol, current_user.ROL_id_rol) if current_user.ROL_id_rol else None
    role_name = (rol.nombre_rol if rol else "").upper()

    # Bloquea cualquier rol distinto a SUPER_ADMIN y ADMIN en este módulo
    if role_name not in {"SUPER_ADMIN", "ADMIN"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para gestionar usuarios.",
        )
    return current_user


@router.post(
    "",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_user(
    data: UserCreate,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(require_user_manager),
):
    """Crea un nuevo usuario y su registro en personas."""
    try:
        return UserService.create_user(db, data)
    except UserAlreadyExistsError as exc:
        # Conflicto si el correo o nombre de usuario ya existe
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except UserServiceError as exc:
        # Error de regla de negocio (ej. intentar crear SUPER_ADMIN o rol inexistente)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "",
    response_model=list[UserResponse],
)
def list_users(
    role_name: Optional[str] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: Persona = Depends(require_user_manager),
):
    """Lista usuarios con filtros opcionales por rol y estado."""
    return UserService.list_users(
        db=db,
        role_name=role_name,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/{user_id}",
    response_model=UserResponse,
)
def get_user(
    user_id: int,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(require_user_manager),
):
    """Consulta un usuario por su identificador."""
    try:
        return UserService.get_user(db, user_id)
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{user_id}",
    response_model=UserResponse,
)
def update_user(
    user_id: int,
    data: UserUpdate,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(require_user_manager),
):
    """Actualiza los datos permitidos de un usuario."""
    try:
        return UserService.update_user(db, user_id, data)
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except UserServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.patch(
    "/{user_id}/status",
    response_model=UserResponse,
)
def change_user_status(
    user_id: int,
    data: UserStatusUpdate,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(require_user_manager),
):
    """Activa o desactiva un usuario y revoca sesiones activas al desactivar."""
    try:
        return UserService.change_status(
            db=db,
            user_id=user_id,
            is_active=data.is_active,
            current_user_id=current_user.id_persona,
        )
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except UserServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


class ProfileUpdateRequest(BaseModel):
    per_nombre: Optional[str] = Field(default=None, min_length=1, max_length=60)
    per_apellido: Optional[str] = Field(default=None, min_length=1, max_length=60)
    per_correo: Optional[EmailStr] = None
    per_telefono: Optional[str] = Field(default=None, min_length=5, max_length=60)
    per_direccion: Optional[str] = Field(default=None, min_length=3, max_length=60)
    current_password: Optional[str] = Field(default=None, min_length=1)
    new_password: Optional[str] = Field(default=None, min_length=6, max_length=128)


@router.get("/me", response_model=UserResponse)
def get_my_profile(
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
):
    """SYS-FR-004 | Consulta el perfil del usuario autenticado."""
    try:
        return UserService.get_user(db, current_user.id_persona)
    except UserNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch("/me", response_model=UserResponse)
def update_my_profile(
    payload: ProfileUpdateRequest,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
):
    """SYS-FR-004 | Actualiza datos propios; exige contraseña actual si cambia clave."""
    if payload.new_password and not payload.current_password:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Debes ingresar tu contraseña actual para cambiarla.",
        )

    try:
        # Reutiliza tu lógica de actualización pasando solo campos permitidos
        # (nunca ROL_id_rol) y validando current_password en tu servicio/auth.
        data_dict = payload.model_dump(
            exclude={"current_password", "new_password"},
            exclude_none=True,
        )
        return UserService.update_own_profile(
            db=db,
            user_id=current_user.id_persona,
            data=data_dict,
            current_password=payload.current_password,
            new_password=payload.new_password,
        )
    except UserAlreadyExistsError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="El correo ingresado ya está en uso.",
        ) from exc
    except UserServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc