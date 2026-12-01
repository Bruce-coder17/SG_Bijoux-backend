from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.m2_catalogo.category import Category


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
