"""Acceso a datos del Módulo 4 para pagos."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.m3_inv_carrito.cart_order import Order
from app.models.m4_operaciones.payment import Payment


class PaymentRepository:
    """Consultas y persistencia de pagos y del pedido asociado."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_order(self, order_id: int) -> Order | None:
        """Obtiene un pedido por id."""
        return self.db.get(Order, order_id)

    def get_by_order_id(self, order_id: int) -> Payment | None:
        """Obtiene el pago de un pedido, si existe."""
        return self.db.execute(
            select(Payment).where(Payment.order_id == order_id)
        ).scalar_one_or_none()

    def save(self, payment: Payment) -> Payment:
        """Agrega o actualiza el pago dentro de la transacción actual."""
        self.db.add(payment)
        self.db.flush()
        return payment