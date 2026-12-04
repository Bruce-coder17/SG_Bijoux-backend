from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.m5_postventa.postventa import Pqrs
from app.repositories.m5_postventa.postventa_repository import (
    create_pqrs_record,
    get_user_order_by_id,
)


class PedidoNoEncontradoError(LookupError):
    """Error cuando el pedido vinculado no existe o no pertenece al cliente."""


def registrar_pqrs(
    db: Session,
    cliente_id: int,
    tipo: str,
    asunto: str,
    descripcion: str,
    order_id: int | None = None,
) -> Pqrs:
    """Valida el pedido opcional y registra una PQRS para el cliente."""
    if order_id is not None:
        pedido = get_user_order_by_id(db=db, order_id=order_id, user_id=cliente_id)
        if pedido is None:
            raise PedidoNoEncontradoError(
                "El pedido relacionado no existe o no pertenece a tu cuenta."
            )

    try:
        return create_pqrs_record(
            db=db,
            cliente_id=cliente_id,
            tipo=tipo,
            asunto=asunto,
            descripcion=descripcion,
            order_id=order_id,
        )
    except SQLAlchemyError:
        db.rollback()
        raise