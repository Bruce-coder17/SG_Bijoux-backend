"""Endpoints del Módulo 4: Operaciones y Pagos (E-028 a E-035)."""

from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session

from app.api.dependencies import require_roles
from app.domain.enums import PaymentMethod, UserRole
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona
from app.schemas.m4_operaciones.payment import PaymentOut
from app.services.m4_operaciones.payment_services import PaymentService

router = APIRouter(tags=["Módulo 4 - Operaciones y Pagos"])


@router.post(
    "/api/v1/pagos",
    response_model=PaymentOut,
    status_code=status.HTTP_201_CREATED,
    summary="E-028 Registrar soporte de pago",
)
async def create_payment(
    order_id: int = Form(...),
    method: PaymentMethod = Form(...),
    reference: str = Form(..., min_length=3, max_length=255),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user: Persona = Depends(require_roles(UserRole.CLIENTE.value)),
):
    """SYS-FR-023; SYS-FR-024 | Cliente propietario | Seleccionar método de pago y registrar soporte."""
    return await PaymentService(db).create_payment(
        order_id, method, reference, file, current_user
    )


@router.get("/api/v1/pagos", status_code=status.HTTP_200_OK, summary="E-029 Consultar pagos")
def list_payments() -> dict[str, str]:
    """SYS-FR-024; SYS-FR-025 | Cliente propietario; Vendedor | Consultar pagos y soportes registrados."""
    return {"endpoint": "E-029", "status": "pendiente_implementacion"}


@router.patch("/api/v1/pagos/{id}", status_code=status.HTTP_200_OK, summary="E-030 Aprobar o rechazar pago")
def review_payment(id: int) -> dict[str, str]:
    """SYS-FR-025 | Vendedor | Aprobar o rechazar manualmente el pago validando monto y referencia."""
    return {"endpoint": "E-030", "id": str(id), "status": "pendiente_implementacion"}


@router.post("/api/v1/ventas", status_code=status.HTTP_201_CREATED, summary="E-031 Registrar venta y descontar stock")
def create_sale() -> dict[str, str]:
    """SYS-FR-026 | Vendedor | Registrar venta única de pedido con pago aprobado y descontar stock."""
    return {"endpoint": "E-031", "status": "pendiente_implementacion"}


@router.get("/api/v1/pedidos", status_code=status.HTTP_200_OK, summary="E-032 Listar pedidos en proceso")
def list_orders() -> dict[str, str]:
    """SYS-FR-019 | Cliente; Vendedor; Administrador | Consultar pedidos activos en proceso según rol."""
    return {"endpoint": "E-032", "status": "pendiente_implementacion"}


@router.patch("/api/v1/pedidos/{id}", status_code=status.HTTP_200_OK, summary="E-033 Actualizar o avanzar pedido")
def update_order(id: int) -> dict[str, str]:
    """SYS-FR-017; SYS-FR-019 | Cliente propietario; Vendedor | Modificar ítems o avanzar fase operativa."""
    return {"endpoint": "E-033", "id": str(id), "status": "pendiente_implementacion"}


@router.get("/api/v1/ventas/{id}/comprobante", status_code=status.HTTP_200_OK, summary="E-034 Consultar comprobante de venta")
def get_sale_receipt(id: int) -> dict[str, str]:
    """SYS-FR-027 | Cliente propietario; Vendedor | Generar y consultar comprobante digital de venta."""
    return {"endpoint": "E-034", "id": str(id), "status": "pendiente_implementacion"}


@router.get("/api/v1/notificaciones/mias", status_code=status.HTTP_200_OK, summary="E-035 Consultar notificaciones del cliente")
def get_my_notifications() -> dict[str, str]:
    """SYS-FR-018 | Cliente | Consultar notificaciones internas en plataforma."""
    return {"endpoint": "E-035", "status": "pendiente_implementacion"}