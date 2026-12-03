"""Repositorio SQLAlchemy para Inventario, Carrito, Pedidos y Envío."""

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.m2_catalogo.product import Product
from app.models.m3_inv_carrito.cart_order import (
    CartItem,
    Order,
    OrderShipping,
)


class CartOrderRepository:
    @staticmethod
    def list_inventory_products(
        db: Session,
        producto_id: int | None = None,
        solo_disponibles: bool = False,
    ) -> list[Product]:
        query = select(Product)
        if producto_id is not None:
            query = query.where(Product.id == producto_id)
        if solo_disponibles:
            query = query.where(Product.is_active.is_(True), Product.stock > 0)
        query = query.order_by(Product.id.asc())
        return list(db.scalars(query).all())

    @staticmethod
    def get_product_by_id(db: Session, product_id: int) -> Product | None:
        return db.scalar(select(Product).where(Product.id == product_id))

    @staticmethod
    def list_cart_items_by_user(db: Session, user_id: int) -> list[CartItem]:
        stmt = (
            select(CartItem)
            .options(joinedload(CartItem.product))
            .where(CartItem.user_id == user_id)
            .order_by(CartItem.id.asc())
        )
        return list(db.scalars(stmt).all())

    @staticmethod
    def get_cart_item_by_id_and_user(
        db: Session, item_id: int, user_id: int
    ) -> CartItem | None:
        stmt = (
            select(CartItem)
            .options(joinedload(CartItem.product))
            .where(CartItem.id == item_id, CartItem.user_id == user_id)
        )
        return db.scalar(stmt)

    @staticmethod
    def get_cart_item_by_user_and_product(
        db: Session, user_id: int, product_id: int
    ) -> CartItem | None:
        stmt = (
            select(CartItem)
            .options(joinedload(CartItem.product))
            .where(CartItem.user_id == user_id, CartItem.product_id == product_id)
        )
        return db.scalar(stmt)

    @staticmethod
    def add_cart_item(db: Session, item: CartItem) -> CartItem:
        db.add(item)
        db.flush()
        db.refresh(item)
        return item

    @staticmethod
    def delete_cart_item(db: Session, item: CartItem) -> None:
        db.delete(item)
        db.flush()

    @staticmethod
    def create_order(db: Session, order: Order) -> Order:
        db.add(order)
        db.flush()
        db.refresh(order)
        return order

    @staticmethod
    def get_order_by_id(db: Session, order_id: int) -> Order | None:
        stmt = (
            select(Order)
            .options(joinedload(Order.items), joinedload(Order.shipping))
            .where(Order.id == order_id)
        )
        return db.scalar(stmt)

    @staticmethod
    def get_shipping_by_order_id(db: Session, order_id: int) -> OrderShipping | None:
        stmt = select(OrderShipping).where(OrderShipping.order_id == order_id)
        return db.scalar(stmt)

    @staticmethod
    def save_shipping(db: Session, shipping: OrderShipping) -> OrderShipping:
        db.add(shipping)
        db.flush()
        db.refresh(shipping)
        return shipping