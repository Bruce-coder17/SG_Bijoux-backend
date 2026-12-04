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
    
class PqrsNoEncontradaError(LookupError):
    """Error cuando la PQRS consultada o gestionada no existe."""


class PqrsBloqueadaError(RuntimeError):
    """Error cuando se intenta alterar o eliminar una respuesta ya registrada (409)."""


def listar_pqrs_por_rol(
    db: Session,
    rol: str,
    user_id: int,
) -> list[Pqrs]:
    """Devuelve solo las PQRS propias al CLIENTE o toda la bandeja al VENDEDOR."""
    rol_normalizado = rol.upper()
    if rol_normalizado == "VENDEDOR":
        return list_pqrs(db=db, cliente_id=None)
    return list_pqrs(db=db, cliente_id=user_id)


def gestionar_pqrs(
    db: Session,
    pqrs_id: int,
    respuesta: str,
    estado: str,
) -> Pqrs:
    """Registra respuesta y actualiza estado; bloquea cambios si ya hay respuesta."""
    pqrs = get_pqrs_by_id(db=db, pqrs_id=pqrs_id)
    if pqrs is None:
        raise PqrsNoEncontradaError("La solicitud PQRS indicada no existe.")

    if pqrs.respuesta and pqrs.respuesta.strip():
        raise PqrsBloqueadaError(
            "Esta PQRS ya tiene una respuesta registrada y no puede alterarse ni eliminarse."
        )

    try:
        return save_pqrs_gestion(
            db=db,
            pqrs=pqrs,
            respuesta=respuesta,
            estado=estado,
        )
    except SQLAlchemyError:
        db.rollback()
        raise