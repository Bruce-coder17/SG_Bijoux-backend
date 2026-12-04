from datetime import datetime
from sqlalchemy.orm import Session

from app.models.m3_inv_carrito.cart_order import Order
from app.repositories.m5_postventa.compras_repository import list_compras_by_user


class FiltroFechaInvalidoError(ValueError):
    """Error cuando fecha_inicio es posterior a fecha_fin."""


def _serializar_compra(order: Order) -> dict:
    """Convierte un modelo Order ORM en estructura de respuesta del historial."""
    return {
        "id": order.id,
        "numero_comprobante": f"PED-{order.id:06d}",
        "status": order.status,
        "subtotal": order.subtotal,
        "shipping_cost": order.shipping_cost,
        "total": order.total,
        "created_at": order.created_at,
        "shipping_status": order.shipping.status if order.shipping else None,
        "items": [
            {
                "id": item.id,
                "product_id": item.product_id,
                "product_name": item.product_name,
                "unit_price": item.unit_price,
                "quantity": item.quantity,
                "line_total": item.line_total,
            }
            for item in (order.items or [])
        ],
    }


def consultar_mis_compras(
    db: Session,
    user_id: int,
    estado: str | None = None,
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
) -> list[dict]:
    """Obtiene el historial permanente de compras del cliente autenticado."""
    if fecha_inicio and fecha_fin:
        d_ini = datetime.strptime(fecha_inicio, "%Y-%m-%d").date()
        d_fin = datetime.strptime(fecha_fin, "%Y-%m-%d").date()
        if d_ini > d_fin:
            raise FiltroFechaInvalidoError(
                "La fecha inicial no puede ser mayor que la fecha final."
            )

    orders = list_compras_by_user(
        db=db,
        user_id=user_id,
        estado=estado,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
    )
    return [_serializar_compra(order) for order in orders]