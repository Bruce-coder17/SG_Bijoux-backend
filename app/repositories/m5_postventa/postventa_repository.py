from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.m3_inv_carrito.cart_order import Order, OrderItem
from app.models.m5_postventa.postventa import Devolucion, Pqrs


def get_user_order_by_id(db: Session, order_id: int, user_id: int) -> Order | None:
    return db.scalar(select(Order).where(Order.id == order_id, Order.user_id == user_id))


def create_pqrs_record(
    db: Session, cliente_id: int, tipo: str, asunto: str, descripcion: str, order_id: int | None = None
) -> Pqrs:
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
    stmt = select(Pqrs)
    if cliente_id is not None:
        stmt = stmt.where(Pqrs.cliente_id == cliente_id)
    return list(db.scalars(stmt.order_by(Pqrs.id.desc())).all())


def get_pqrs_by_id(db: Session, pqrs_id: int) -> Pqrs | None:
    return db.scalar(select(Pqrs).where(Pqrs.id == pqrs_id))


def save_pqrs_gestion(db: Session, pqrs: Pqrs, respuesta: str, estado: str) -> Pqrs:
    pqrs.respuesta = respuesta
    pqrs.estado = estado
    db.commit()
    db.refresh(pqrs)
    return pqrs


def get_order_item_for_client(
    db: Session, order_id: int, product_id: int, user_id: int
) -> tuple[Order, OrderItem] | None:
    row = db.execute(
        select(Order, OrderItem)
        .join(OrderItem, OrderItem.order_id == Order.id)
        .where(Order.id == order_id, Order.user_id == user_id, OrderItem.product_id == product_id)
    ).first()
    return (row[0], row[1]) if row else None


def get_cantidad_devuelta_activa(db: Session, order_id: int, product_id: int) -> int:
    total = db.scalar(
        select(func.coalesce(func.sum(Devolucion.cantidad), 0)).where(
            Devolucion.order_id == order_id,
            Devolucion.product_id == product_id,
            Devolucion.estado != "RECHAZADA",
        )
    )
    return int(total or 0)


def create_devolucion_record(
    db: Session, cliente_id: int, order_id: int, product_id: int, cantidad: int, motivo: str, evidencia_url: str
) -> Devolucion:
    dev = Devolucion(
        codigo="TEMP",
        cliente_id=cliente_id,
        order_id=order_id,
        product_id=product_id,
        cantidad=cantidad,
        motivo=motivo,
        evidencia_url=evidencia_url,
        estado="PENDIENTE",
    )
    db.add(dev)
    db.flush()
    dev.codigo = f"DEV-{dev.id:06d}"
    db.commit()
    db.refresh(dev)
    return dev


def list_devoluciones(db: Session, cliente_id: int | None = None) -> list[Devolucion]:
    stmt = select(Devolucion)
    if cliente_id is not None:
        stmt = stmt.where(Devolucion.cliente_id == cliente_id)
    return list(db.scalars(stmt.order_by(Devolucion.id.desc())).all())

def get_devolucion_by_id(db: Session, devolucion_id: int) -> Devolucion | None:
    return db.scalar(select(Devolucion).where(Devolucion.id == devolucion_id))


def save_devolucion_gestion(
    db: Session, devolucion: Devolucion, decision: str, observaciones: str
) -> Devolucion:
    devolucion.estado = decision
    devolucion.observaciones_vendedor = observaciones
    db.commit()
    db.refresh(devolucion)
    return devolucion