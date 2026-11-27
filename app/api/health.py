"""Endpoints de verificación de estado de la API y conectividad con MySQL."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.infrastructure.database.session import get_db

router = APIRouter(tags=["Health"])


@router.get("/health", summary="Verificar que la API está activa")
def health_check() -> dict[str, str]:
    """Confirma que el servicio FastAPI está respondiendo."""
    return {"status": "ok", "service": "sg-bijoux-api"}


@router.get("/health/ready", summary="Verificar conexión con MySQL")
def readiness_check(db: Session = Depends(get_db)) -> dict[str, str]:
    """Ejecuta una consulta ligera para comprobar disponibilidad de la base de datos."""
    try:
        db.execute(text("SELECT 1"))
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Base de datos no disponible",
        ) from exc

    return {"status": "ready", "database": "connected"}