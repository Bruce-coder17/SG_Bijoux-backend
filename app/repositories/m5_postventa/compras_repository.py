from datetime import datetime, time
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.models.m3_inv_carrito.cart_order import Order


def list_compras_by_user(
    db: Session,
    user_id: int,
    estado: str | None = None,
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
) -> list[Order]:
    """Consulta las compras/pedidos de un cliente con filtros opcionales de estado y fecha."""
    stmt = (
        select(Order)
        .options(selectinload(Order.items), selectinload(Order.shipping))
        .where(Order.user_id == user_id)
    )

    if estado and estado.strip().upper() != "TODOS":
        stmt = stmt.where(Order.status == estado.strip().upper())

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

    stmt = stmt.order_by(Order.created_at.desc(), Order.id.desc())
    return list(db.scalars(stmt).all())