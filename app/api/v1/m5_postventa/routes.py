from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.database import get_db  # Ajusta a tu dependencia real de DB
from app.core.security import get_current_user  # Ajusta a tu dependencia real de auth
from app.schemas.m5_postventa.pqrs_schema import PqrsCreate, PqrsResponse
from app.services.m5_postventa.pqrs_service import PqrsService

router = APIRouter()


@router.post(
    "/pqrs",
    response_model=PqrsResponse,
    status_code=status.HTTP_201_CREATED,
)
def crear_pqrs(
    payload: PqrsCreate,
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = PqrsService(db)
    return service.registrar_pqrs(payload=payload, current_user=current_user)


@router.get(
    "/pqrs",
    response_model=list[PqrsResponse],
    status_code=status.HTTP_200_OK,
)
def listar_pqrs(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user),
):
    service = PqrsService(db)
    return service.listar_pqrs(current_user=current_user)