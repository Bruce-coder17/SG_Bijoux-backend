from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security_deps import require_roles
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona, Usuario
from app.schemas.m5_postventa.compras import CompraHistorialResponse
from app.services.m5_postventa.compras_service import (
    FiltroFechaInvalidoError,
    consultar_mis_compras,
)

router = APIRouter(tags=["Módulo 5 - Comprobantes y Postventa"])


def _validar_formato_fecha(fecha: str | None, nombre_campo: str) -> str | None:
    if fecha is None:
        return None
    try:
        datetime.strptime(fecha, "%Y-%m-%d")
        return fecha
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"El parámetro {nombre_campo} debe tener formato YYYY-MM-DD.",
        ) from exc


@router.get(
    "/api/v1/compras/mias",
    response_model=list[CompraHistorialResponse],
    status_code=status.HTTP_200_OK,
    summary="E-036 Consultar historial de compras propio",
)
def get_mis_compras(
    estado: str | None = Query(default=None),
    fecha_inicio: str | None = Query(default=None),
    fecha_fin: str | None = Query(default=None),
    current_auth: tuple[Usuario, Persona, str, str] = Depends(require_roles("CLIENTE")),
    db: Session = Depends(get_db),
) -> list[CompraHistorialResponse]:
    """SYS-FR-028 | Cliente | Devuelve solo las compras asociadas al cliente autenticado."""
    _, persona, _, _ = current_auth
    f_ini = _validar_formato_fecha(fecha_inicio, "fecha_inicio")
    f_fin = _validar_formato_fecha(fecha_fin, "fecha_fin")

    try:
        compras = consultar_mis_compras(
            db=db,
            user_id=persona.id_persona,
            estado=estado,
            fecha_inicio=f_ini,
            fecha_fin=f_fin,
        )
        return [CompraHistorialResponse(**item) for item in compras]
    except FiltroFechaInvalidoError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc