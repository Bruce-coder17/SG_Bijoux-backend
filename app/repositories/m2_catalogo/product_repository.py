from decimal import Decimal
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.m2_catalogo.category import Category
from app.models.m2_catalogo.product import Product


class ProductRepository:
    @staticmethod
    def get_by_id(db: Session, product_id: int) -> Product | None:
        return db.scalar(
            select(Product)
            .options(joinedload(Product.category))
            .where(Product.id == product_id)
        )

    @staticmethod
    def get_by_sku(db: Session, sku: str) -> Product | None:
        normalized = sku.strip().lower()
        return db.scalar(select(Product).where(func.lower(Product.sku) == normalized))

    @staticmethod
    def list_products(
        db: Session,
        q: str | None = None,
        categoria: str | None = None,
        precio_max: Decimal | float | None = None,
        disponible: bool | None = None,
        incluir_inactivos: bool = False,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Product]:
        query = select(Product).options(joinedload(Product.category))

        if not incluir_inactivos:
            query = query.where(Product.is_active.is_(True))

        if categoria and categoria.strip():
            raw_cat = categoria.strip()
            if raw_cat.isdigit():
                query = query.where(Product.category_id == int(raw_cat))
            else:
                query = query.join(
                    Category, Product.category_id == Category.id
                ).where(func.lower(Category.name) == raw_cat.lower())

        if q and q.strip():
            pattern = f"%{q.strip().lower()}%"
            query = query.where(
                or_(
                    func.lower(Product.name).like(pattern),
                    func.lower(Product.sku).like(pattern),
                    func.lower(Product.color).like(pattern),
                    func.lower(Product.line).like(pattern),
                )
            )

        if precio_max is not None:
            query = query.where(Product.price <= Decimal(str(precio_max)))

        if disponible is not None:
            if disponible:
                query = query.where(Product.is_active.is_(True), Product.stock > 0)
            else:
                query = query.where(
                    or_(Product.is_active.is_(False), Product.stock <= 0)
                )

        query = query.order_by(Product.id.desc()).offset(skip).limit(limit)
        return list(db.scalars(query).unique().all())

    @staticmethod
    def create(db: Session, product: Product) -> Product:
        db.add(product)
        db.commit()
        db.refresh(product)
        return ProductRepository.get_by_id(db, product.id) or product

    @staticmethod
    def save(db: Session, product: Product) -> Product:
        db.commit()
        db.refresh(product)
        return ProductRepository.get_by_id(db, product.id) or product