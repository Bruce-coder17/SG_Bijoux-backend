"""Servicios de negocio del Módulo 3: Inventario, Carrito, Pedidos y Envío."""

from decimal import Decimal
from sqlalchemy.orm import Session

from app.models.m3_inv_carrito.cart_order import (
    CartItem,
    Order,
    OrderItem,
    OrderShipping,
)
from app.repositories.m3_inv_carrito.cart_order_repository import CartOrderRepository
from app.schemas.m3_inv_carrito.schemas import (
    CartItemAddRequest,
    CartItemResponse,
    CartItemUpdateRequest,
    CartResponse,
    InventoryItemResponse,
    OrderItemResponse,
    OrderResponse,
    OrderShippingResponse,
    OrderShippingUpsertRequest,
)


class M3DomainError(Exception):
    """Error base de dominio del Módulo 3."""


class M3NotFoundError(M3DomainError):
    """Recurso no encontrado."""


class M3StockError(M3DomainError):
    """Producto inactivo, agotado o sin stock suficiente."""


class M3ForbiddenError(M3DomainError):
    """Acceso no autorizado sobre un recurso."""


class CartOrderService:
    @staticmethod
    def _build_cart_item_response(item: CartItem) -> CartItemResponse:
        product = item.product
        unit_price = Decimal(str(product.price))
        stock_available = int(product.stock)
        is_active = bool(product.is_active)
        line_subtotal = unit_price * Decimal(item.quantity)

        return CartItemResponse(
            id=item.id,
            product_id=item.product_id,
            sku=product.sku,
            name=product.name,
            unit_price=unit_price,
            image_url=product.image_url,
            stock_available=stock_available,
            is_product_active=is_active,
            quantity=item.quantity,
            selected=item.selected,
            line_subtotal=line_subtotal,
        )

    @staticmethod
    def get_inventory(
        db: Session,
        producto_id: int | None = None,
        solo_disponibles: bool = False,
    ) -> list[InventoryItemResponse]:
        """SYS-FR-013; SYS-FR-014: Consulta existencias y disponibilidad."""
        products = CartOrderRepository.list_inventory_products(
            db=db,
            producto_id=producto_id,
            solo_disponibles=solo_disponibles,
        )
        if producto_id is not None and not products:
            raise M3NotFoundError(f"No existe el producto con id {producto_id}.")

        return [
            InventoryItemResponse(
                id=p.id,
                sku=p.sku,
                name=p.name,
                price=Decimal(str(p.price)),
                stock=int(p.stock),
                category_id=p.category_id,
                image_url=p.image_url,
                is_active=bool(p.is_active),
                available=bool(p.is_active) and int(p.stock) > 0,
            )
            for p in products
        ]

    @staticmethod
    def get_cart(db: Session, user_id: int) -> CartResponse:
        """SYS-FR-016; SYS-FR-017: Consulta ítems, selección y subtotal en COP."""
        raw_items = CartOrderRepository.list_cart_items_by_user(db=db, user_id=user_id)
        item_responses = [
            CartOrderService._build_cart_item_response(it) for it in raw_items
        ]

        total_units = sum(it.quantity for it in item_responses)
        selected = [it for it in item_responses if it.selected]
        selected_units = sum(it.quantity for it in selected)
        subtotal_selected = sum(
            (it.line_subtotal for it in selected), Decimal("0.00")
        )

        return CartResponse(
            items=item_responses,
            total_units=total_units,
            selected_items_count=len(selected),
            selected_units=selected_units,
            subtotal_selected=subtotal_selected,
        )

    @staticmethod
    def add_cart_item(
        db: Session, user_id: int, payload: CartItemAddRequest
    ) -> CartResponse:
        """SYS-FR-016: Agrega producto del catálogo al carrito validando stock."""
        product = CartOrderRepository.get_product_by_id(
            db=db, product_id=payload.product_id
        )
        if product is None:
            raise M3NotFoundError("El producto seleccionado no existe en el catálogo.")

        if not product.is_active or int(product.stock) <= 0:
            raise M3StockError("El producto está agotado o no disponible.")

        existing = CartOrderRepository.get_cart_item_by_user_and_product(
            db=db, user_id=user_id, product_id=payload.product_id
        )
        current_qty = existing.quantity if existing else 0
        next_qty = current_qty + payload.quantity

        if next_qty > int(product.stock):
            raise M3StockError(
                f"Stock insuficiente. Solo hay {product.stock} unidad(es) disponible(s)."
            )

        if existing:
            existing.quantity = next_qty
            existing.selected = True
        else:
            new_item = CartItem(
                user_id=user_id,
                product_id=payload.product_id,
                quantity=payload.quantity,
                selected=True,
            )
            CartOrderRepository.add_cart_item(db=db, item=new_item)

        db.commit()
        return CartOrderService.get_cart(db=db, user_id=user_id)

    @staticmethod
    def update_cart_item(
        db: Session, user_id: int, item_id: int, payload: CartItemUpdateRequest
    ) -> CartResponse:
        """SYS-FR-017: Actualiza cantidad o estado de selección de un ítem."""
        item = CartOrderRepository.get_cart_item_by_id_and_user(
            db=db, item_id=item_id, user_id=user_id
        )
        if item is None:
            raise M3NotFoundError("Ítem no encontrado en tu carrito.")

        if payload.quantity is not None:
            if not item.product.is_active or int(item.product.stock) <= 0:
                raise M3StockError("El producto no está disponible actualmente.")
            if payload.quantity > int(item.product.stock):
                raise M3StockError(
                    f"No puedes superar las {item.product.stock} unidad(es) disponibles."
                )
            item.quantity = payload.quantity

        if payload.selected is not None:
            item.selected = payload.selected

        db.commit()
        return CartOrderService.get_cart(db=db, user_id=user_id)

    @staticmethod
    def delete_cart_item(db: Session, user_id: int, item_id: int) -> None:
        """SYS-FR-017: Elimina un ítem del carrito del usuario."""
        item = CartOrderRepository.get_cart_item_by_id_and_user(
            db=db, item_id=item_id, user_id=user_id
        )
        if item is None:
            raise M3NotFoundError("Ítem no encontrado en tu carrito.")

        CartOrderRepository.delete_cart_item(db=db, item=item)
        db.commit()

    @staticmethod
    def create_order_from_cart(db: Session, user_id: int) -> OrderResponse:
        """SYS-FR-016; SYS-FR-017: Crea pedido desde ítems seleccionados y descuenta stock."""
        cart_items = CartOrderRepository.list_cart_items_by_user(
            db=db, user_id=user_id
        )
        selected_items = [it for it in cart_items if it.selected]

        if not selected_items:
            raise M3StockError(
                "Debes seleccionar al menos un producto en el carrito para crear el pedido."
            )

        subtotal = Decimal("0.00")
        order_lines: list[OrderItem] = []

        for item in selected_items:
            product = item.product
            if not product.is_active or int(product.stock) < item.quantity:
                raise M3StockError(
                    f"Stock insuficiente para '{product.name}' (disponible: {product.stock})."
                )

            product.stock = int(product.stock) - item.quantity
            unit_price = Decimal(str(product.price))
            line_total = unit_price * Decimal(item.quantity)
            subtotal += line_total

            order_lines.append(
                OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    unit_price=unit_price,
                    quantity=item.quantity,
                    line_total=line_total,
                )
            )

        shipping_cost = Decimal("0.00")
        total = subtotal + shipping_cost

        order = Order(
            user_id=user_id,
            status="PENDIENTE_PAGO",
            subtotal=subtotal,
            shipping_cost=shipping_cost,
            total=total,
            items=order_lines,
        )
        CartOrderRepository.create_order(db=db, order=order)

        for item in selected_items:
            CartOrderRepository.delete_cart_item(db=db, item=item)

        db.commit()
        created = CartOrderRepository.get_order_by_id(db=db, order_id=order.id)
        return OrderResponse(
            id=created.id,
            user_id=created.user_id,
            status=created.status,
            subtotal=created.subtotal,
            shipping_cost=created.shipping_cost,
            total=created.total,
            items=[OrderItemResponse.model_validate(i) for i in created.items],
            shipping=None,
        )

    @staticmethod
    def upsert_order_shipping(
        db: Session,
        order_id: int,
        user_id: int,
        role_name: str,
        payload: OrderShippingUpsertRequest,
    ) -> OrderShippingResponse:
        """SYS-FR-022: Registra o actualiza los datos de envío del pedido."""
        order = CartOrderRepository.get_order_by_id(db=db, order_id=order_id)
        if order is None:
            raise M3NotFoundError("Pedido no encontrado.")

        if order.user_id != user_id and role_name.upper() not in {
            "ADMIN",
            "SUPER_ADMIN",
            "VENDEDOR",
        }:
            raise M3ForbiddenError("No tienes permiso sobre este pedido.")

        shipping = CartOrderRepository.get_shipping_by_order_id(
            db=db, order_id=order_id
        )
        if shipping is None:
            shipping = OrderShipping(
                order_id=order_id,
                recipient_name=payload.recipient_name,
                phone=payload.phone,
                city=payload.city,
                address=payload.address,
                notes=payload.notes,
                shipping_cost=payload.shipping_cost,
                status="CONFIRMADO",
            )
        else:
            shipping.recipient_name = payload.recipient_name
            shipping.phone = payload.phone
            shipping.city = payload.city
            shipping.address = payload.address
            shipping.notes = payload.notes
            shipping.shipping_cost = payload.shipping_cost
            shipping.status = "CONFIRMADO"

        order.shipping_cost = payload.shipping_cost
        order.total = Decimal(str(order.subtotal)) + Decimal(str(payload.shipping_cost))

        CartOrderRepository.save_shipping(db=db, shipping=shipping)
        db.commit()
        return OrderShippingResponse.model_validate(shipping)

    @staticmethod
    def get_order_shipping(
        db: Session, order_id: int, user_id: int, role_name: str
    ) -> OrderShippingResponse:
        """SYS-FR-022: Consulta los datos y estado de envío del pedido."""
        order = CartOrderRepository.get_order_by_id(db=db, order_id=order_id)
        if order is None:
            raise M3NotFoundError("Pedido no encontrado.")

        if order.user_id != user_id and role_name.upper() not in {
            "ADMIN",
            "SUPER_ADMIN",
            "VENDEDOR",
        }:
            raise M3ForbiddenError("No tienes permiso para consultar este envío.")

        shipping = CartOrderRepository.get_shipping_by_order_id(
            db=db, order_id=order_id
        )
        if shipping is None:
            raise M3NotFoundError("El pedido aún no tiene información de envío.")

        return OrderShippingResponse.model_validate(shipping)