from datetime import datetime, timedelta, timezone

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.m5_postventa.postventa import Devolucion, Pqrs
from app.repositories.m5_postventa.postventa_repository import (
    create_devolucion_record,
    create_pqrs_record,
    get_cantidad_devuelta_activa,
    get_devolucion_by_id,
    get_order_item_for_client,
    get_pqrs_by_id,
    get_user_order_by_id,
    list_devoluciones,
    list_pqrs,
    save_devolucion_gestion,
    save_pqrs_gestion,
)

DIAS_GARANTIA_DEVOLUCION = 30
ESTADOS_PEDIDO_NO_ELEGIBLES = {"CANCELADO", "PENDIENTE"}
ESTADOS_DEVOLUCION_RESUELTOS = {"APROBADA", "RECHAZADA"}


class PedidoNoEncontradoError(LookupError):
    pass


class PqrsNoEncontradaError(LookupError):
    pass


class PqrsBloqueadaError(RuntimeError):
    pass


class CompraOProductoNoEncontradoError(LookupError):
    pass


class DevolucionNoElegibleError(RuntimeError):
    pass


class DevolucionNoEncontradaError(LookupError):
    pass


class DevolucionYaGestionadaError(RuntimeError):
    pass


def registrar_pqrs(
    db: Session,
    cliente_id: int,
    tipo: str,
    asunto: str,
    descripcion: str,
    order_id: int | None = None,
) -> Pqrs:
    if order_id is not None and get_user_order_by_id(db, order_id=order_id, user_id=cliente_id) is None:
        raise PedidoNoEncontradoError("El pedido indicado no existe o no pertenece al cliente.")
    try:
        return create_pqrs_record(db, cliente_id, tipo, asunto, descripcion, order_id)
    except SQLAlchemyError:
        db.rollback()
        raise


def listar_pqrs_por_rol(db: Session, rol: str, user_id: int) -> list[Pqrs]:
    return list_pqrs(db, cliente_id=None if rol.upper() == "VENDEDOR" else user_id)


def gestionar_pqrs(db: Session, pqrs_id: int, respuesta: str, estado: str) -> Pqrs:
    pqrs = get_pqrs_by_id(db, pqrs_id=pqrs_id)
    if pqrs is None:
        raise PqrsNoEncontradaError("La PQRS solicitada no existe.")
    if pqrs.respuesta is not None and pqrs.respuesta.strip():
        raise PqrsBloqueadaError("La respuesta ya fue registrada y no puede modificarse.")
    try:
        return save_pqrs_gestion(db, pqrs, respuesta=respuesta, estado=estado)
    except SQLAlchemyError:
        db.rollback()
        raise


def solicitar_devolucion(
    db: Session,
    cliente_id: int,
    order_id: int,
    product_id: int,
    cantidad: int,
    motivo: str,
    evidencia_url: str,
) -> Devolucion:
    res = get_order_item_for_client(db, order_id=order_id, product_id=product_id, user_id=cliente_id)
    if res is None:
        raise CompraOProductoNoEncontradoError("La compra o el producto no existe en tu historial.")
    order, item = res
    if (order.status or "").strip().upper() in ESTADOS_PEDIDO_NO_ELEGIBLES:
        raise DevolucionNoElegibleError("La compra no es elegible para devolución por su estado.")
    if order.created_at is not None:
        ahora = datetime.now(timezone.utc).replace(tzinfo=None)
        if ahora - order.created_at > timedelta(days=DIAS_GARANTIA_DEVOLUCION):
            raise DevolucionNoElegibleError("La compra supera el plazo de garantía para devolución.")
    disponible = item.quantity - get_cantidad_devuelta_activa(db, order_id=order_id, product_id=product_id)
    if cantidad > disponible:
        raise DevolucionNoElegibleError(f"La cantidad supera las unidades disponibles ({max(disponible, 0)}).")
    try:
        return create_devolucion_record(db, cliente_id, order_id, product_id, cantidad, motivo, evidencia_url)
    except SQLAlchemyError:
        db.rollback()
        raise


def listar_devoluciones_por_rol(db: Session, rol: str, user_id: int) -> list[Devolucion]:
    return list_devoluciones(db, cliente_id=None if rol.upper() == "VENDEDOR" else user_id)


def gestionar_devolucion(
    db: Session,
    devolucion_id: int,
    decision: str,
    observaciones: str,
) -> Devolucion:
    devolucion = get_devolucion_by_id(db, devolucion_id=devolucion_id)
    if devolucion is None:
        raise DevolucionNoEncontradaError("La solicitud de devolución no existe.")
    if (devolucion.estado or "").strip().upper() in ESTADOS_DEVOLUCION_RESUELTOS:
        raise DevolucionYaGestionadaError(
            "La devolución ya fue resuelta de forma definitiva y no puede modificarse."
        )
    try:
        return save_devolucion_gestion(
            db=db,
            devolucion=devolucion,
            decision=decision,
            observaciones=observaciones,
        )
    except SQLAlchemyError:
        db.rollback()
        raise