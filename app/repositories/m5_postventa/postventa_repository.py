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


def list_pqrs(db: Session, cliente_id: int | None = None) -> list[Pqrs]:
    """Lista las PQRS de un cliente específico o todas si cliente_id es None."""
    stmt = select(Pqrs)
    if cliente_id is not None:
        stmt = stmt.where(Pqrs.cliente_id == cliente_id)
    stmt = stmt.order_by(Pqrs.created_at.desc(), Pqrs.id.desc())
    return list(db.scalars(stmt).all())


def get_pqrs_by_id(db: Session, pqrs_id: int) -> Pqrs | None:
    """Obtiene una PQRS por su identificador primario."""
    stmt = select(Pqrs).where(Pqrs.id == pqrs_id)
    return db.scalar(stmt)


def save_pqrs_gestion(
    db: Session,
    pqrs: Pqrs,
    respuesta: str,
    estado: str,
) -> Pqrs:
    """Guarda la respuesta y el nuevo estado de una PQRS."""
    pqrs.respuesta = respuesta
    pqrs.estado = estado
    db.commit()
    db.refresh(pqrs)
    return pqrs