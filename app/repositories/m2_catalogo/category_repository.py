from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.m2_catalogo.category import Category
from app.models.m2_catalogo.product import Product


class CategoryRepository:
    @staticmethod
    def get_by_id(db: Session, category_id: int) -> Category | None:
        return db.scalar(select(Category).where(Category.id == category_id))

    @staticmethod
    def get_by_name(db: Session, name: str) -> Category | None:
        normalized = name.strip().lower()
        return db.scalar(
            select(Category).where(func.lower(Category.name) == normalized)
        )

    @staticmethod
    def count_active_products(db: Session, category_id: int) -> int:
        count = db.scalar(
            select(func.count(Product.id)).where(
                Product.category_id == category_id,
                Product.is_active.is_(True),
            )
        )
        return int(count or 0)

    @staticmethod
    def list_categories(
        db: Session,
        search: str | None = None,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Category]:
        query = select(Category)
        if is_active is not None:
            query = query.where(Category.is_active == is_active)
        if search and search.strip():
            pattern = f"%{search.strip().lower()}%"
            query = query.where(func.lower(Category.name).like(pattern))
        query = query.order_by(Category.name.asc()).offset(skip).limit(limit)
        return list(db.scalars(query).all())

    @staticmethod
    def create(db: Session, category: Category) -> Category:
        db.add(category)
        db.commit()
        db.refresh(category)
        return category

    @staticmethod
    def save(db: Session, category: Category) -> Category:
        db.commit()
        db.refresh(category)
        return category