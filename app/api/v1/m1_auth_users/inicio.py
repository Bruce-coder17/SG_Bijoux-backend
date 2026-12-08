from fastapi import APIRouter, Depends, File, UploadFile
from sqlalchemy.orm import Session

from app.core.security_deps import get_current_user, require_roles
from app.infrastructure.database.session import get_db
from app.schemas.m1_auth_users.inicio import InicioOut, InicioUpdate
from app.services.m1_auth_users.inicio_service import InicioService

router = APIRouter(prefix="/inicio", tags=["Inicio"])

# Dependencia de roles permitidos para editar
_permitir_edicion = Depends(require_roles("ADMIN", "VENDEDOR"))


@router.get("", response_model=InicioOut)
def get_inicio(db: Session = Depends(get_db)):
    return InicioService(db).obtener_inicio()


@router.patch("", response_model=InicioOut, dependencies=[_permitir_edicion])
def patch_inicio(
    payload: InicioUpdate,
    db: Session = Depends(get_db),
    _current_user=Depends(get_current_user),
):
    return InicioService(db).actualizar_inicio(payload)


@router.post("/imagen", dependencies=[_permitir_edicion])
async def upload_hero_image(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    _current_user=Depends(get_current_user),
):
    url = await InicioService(db).subir_imagen_hero(file)
    return {"hero_imagen_url": url}