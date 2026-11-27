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

# Router de gestión de usuarios expuesto bajo /api/v1/users
router = APIRouter(
    prefix="/api/v1/users",
    tags=["Módulo 6 - Gestión de usuarios"],
)


def require_super_admin(
    current_user: Persona = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Persona:
    """Valida que la persona autenticada tenga rol SUPER_ADMIN."""
    # Obtiene el rol asociado a la persona actual desde la tabla rol
    rol = db.get(Rol, current_user.ROL_id_rol) if current_user.ROL_id_rol else None
    role_name = (rol.nombre_rol if rol else "").upper()

    # Bloquea cualquier rol distinto a SUPER_ADMIN en este módulo
    if role_name != "SUPER_ADMIN":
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
    current_user: Persona = Depends(require_super_admin),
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
        # Error de regla de negocio (ej. intentar crear SUPER_ADMIN)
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
    current_user: Persona = Depends(require_super_admin),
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
    current_user: Persona = Depends(require_super_admin),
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
    current_user: Persona = Depends(require_super_admin),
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
    current_user: Persona = Depends(require_super_admin),
):
    """Activa o desactiva un usuario y revoca sesiones activas al desactivar."""
    try:
        # Se usa current_user.id_persona porque get_current_user retorna Persona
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