from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.m2_catalogo.product import Product


class ProductRepository:
    @staticmethod
    def get_by_id(db: Session, product_id: int) -> Product | None:
        return db.scalar(select(Product).where(Product.id == product_id))

    @staticmethod
    def get_by_sku(db: Session, sku: str) -> Product | None:
        normalized = sku.strip().lower()
        return db.scalar(select(Product).where(func.lower(Product.sku) == normalized))

    @staticmethod
    def create(db: Session, product: Product) -> Product:
        db.add(product)
        db.commit()
        db.refresh(product)
        return product

    @staticmethod
    def save(db: Session, product: Product) -> Product:
        db.commit()
        db.refresh(product)
        return product