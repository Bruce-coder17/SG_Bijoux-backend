"""Lógica de negocio del Módulo 4 para pagos (E-028: SYS-FR-023 y SYS-FR-024)."""

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.domain.enums import OrderStatus, PaymentMethod, PaymentStatus
from app.models.m1_auth_users.user import Persona
from app.models.m3_inv_carrito.cart_order import Order
from app.models.m4_operaciones.payment import Payment
from app.repositories.m4_operaciones.payment_repository import PaymentRepository
from app.utils.files import save_payment_proof


class PaymentService:
    """Registro del método de pago y de su soporte."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = PaymentRepository(db)

    def _get_payable_order(self, order_id: int, current_user: Persona) -> Order:
        """Devuelve el pedido propio del cliente y valida que siga pendiente de pago."""
        order = self.repo.get_order(order_id)
        if order is None or order.user_id != current_user.id_persona:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="El pedido no existe.",
            )
        if order.status != OrderStatus.PENDIENTE_PAGO.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="El pedido no está pendiente de pago.",
            )
        return order

    async def create_payment(
        self,
        order_id: int,
        method: PaymentMethod,
        reference: str,
        file: UploadFile | None,
        current_user: Persona,
    ) -> Payment:
        """E-028: guarda método y soporte del pago y lo deja en verificación.

        Si el pago anterior del pedido fue rechazado, se reemplaza por el nuevo
        (un pedido tiene como máximo un registro de pago).
        """
        order = self._get_payable_order(order_id, current_user)

        clean_reference = reference.strip()
        if len(clean_reference) < 3:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="La referencia de pago es obligatoria.",
            )

        payment = self.repo.get_by_order_id(order.id)
        if payment is not None and payment.status != PaymentStatus.RECHAZADO.value:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Este pedido ya tiene un pago registrado.",
            )
        if payment is None:
            payment = Payment(order_id=order.id)

        # Se valida y guarda el archivo antes de modificar el pago
        proof_path = await save_payment_proof(file) if file is not None else None

        payment.method = method.value
        payment.reference = clean_reference
        payment.proof_path = proof_path
        payment.amount = order.total  # el monto sale del pedido, nunca del cliente
        payment.status = PaymentStatus.EN_VERIFICACION.value
        order.status = OrderStatus.PAGO_EN_VERIFICACION.value

        self.repo.save(payment)
        self.db.commit()
        self.db.refresh(payment)
        return payment