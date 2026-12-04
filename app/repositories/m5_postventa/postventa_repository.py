from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.m3_inv_carrito.cart_order import Order
from app.models.m5_postventa.postventa import Pqrs


def get_user_order_by_id(db: Session, order_id: int, user_id: int) -> Order | None:
    """Obtiene un pedido solo si pertenece al cliente autenticado."""
    stmt = select(Order).where(Order.id == order_id, Order.user_id == user_id)
    return db.scalar(stmt)


def create_pqrs_record(
    db: Session,
    cliente_id: int,
    tipo: str,
    asunto: str,
    descripcion: str,
    order_id: int | None = None,
) -> Pqrs:
    """Crea el registro de PQRS y asigna su código correlativo."""
    pqrs = Pqrs(
        codigo="TEMP",
        cliente_id=cliente_id,
        order_id=order_id,
        tipo=tipo,
        asunto=asunto,
        descripcion=descripcion,
        estado="PENDIENTE",
    )
    db.add(pqrs)
    db.flush()
    pqrs.codigo = f"PQRS-{pqrs.id:06d}"
    db.commit()
    db.refresh(pqrs)
    return pqrs