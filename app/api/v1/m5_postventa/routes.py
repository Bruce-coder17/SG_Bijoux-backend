"""Endpoints del Módulo 5: Comprobantes y Postventa (E-036 a E-045)."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.infrastructure.database.session import get_db
from app.services.m5_postventa import ComprobanteService

router = APIRouter(tags=["Módulo 5 - Comprobantes y Postventa"])


@router.get("/api/v1/compras/mias", status_code=status.HTTP_200_OK, summary="E-036 Historial de compras")
def get_my_purchases(
    fecha: str | None = None,
    estado: str | None = None,
    cliente_id: int = Query(1, gt=0),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    """SYS-FR-028 | Cliente | Consultar historial permanente de compras y pedidos con filtros."""
    service = ComprobanteService(db)
    comprobantes = service.listar_comprobantes_cliente(cliente_id=cliente_id)
    if estado:
        comprobantes = [c for c in comprobantes if c.estado == estado]
    return {
        "endpoint": "E-036",
        "filters": {"fecha": fecha, "estado": estado},
        "total": len(comprobantes),
        "items": [
            {
                "id": c.id,
                "numero_comprobante": c.numero_comprobante,
                "venta_id": c.venta_id,
                "total_pagado": str(c.total_pagado),
                "metodo_pago": c.metodo_pago,
                "estado": c.estado,
                "fecha_emision": c.fecha_emision.isoformat(),
            }
            for c in comprobantes
        ],
    }