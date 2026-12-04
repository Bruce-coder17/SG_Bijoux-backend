from datetime import datetime, time
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.m2_catalogo.product import Product
from app.models.m3_inv_carrito.cart_order import Order, OrderItem

ESTADOS_EXCLUIDOS_REPORTE = (
    "PENDIENTE",
    "PENDIENTE_PAGO",
    "CANCELADO",
    "CANCELADA",
)


def fetch_order_items_for_report(
    db: Session,
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
    product_id: int | None = None,
    category_id: int | None = None,
) -> list[tuple[Order, OrderItem, Product]]:
    """Obtiene pedidos válidos (no pendientes ni cancelados) con su ítem y producto."""
    stmt = (
        select(Order, OrderItem, Product)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .join(Product, Product.id == OrderItem.product_id)
        .where(Order.status.notin_(ESTADOS_EXCLUIDOS_REPORTE))
    )

    if fecha_inicio:
        dt_inicio = datetime.combine(
            datetime.strptime(fecha_inicio, "%Y-%m-%d").date(),
            time.min,
        )
        stmt = stmt.where(Order.created_at >= dt_inicio)

    if fecha_fin:
        dt_fin = datetime.combine(
            datetime.strptime(fecha_fin, "%Y-%m-%d").date(),
            time.max,
        )
        stmt = stmt.where(Order.created_at <= dt_fin)

    if product_id is not None:
        stmt = stmt.where(OrderItem.product_id == product_id)

    if category_id is not None:
        stmt = stmt.where(Product.category_id == category_id)

    return list(db.execute(stmt).all())


def resolve_product_cost(product: Product, order_item: OrderItem) -> Decimal:
    """Usa el costo unitario del producto si existe; si falta, estima con fallback seguro."""
    for attr in ("cost_price", "costo_unitario", "costo"):
        val = getattr(product, attr, None)
        if val is not None:
            return Decimal(str(val))
    return Decimal("0.00")