from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.m2_catalogo.catalog_filter import CatalogFilter


class CatalogFilterRepository:
    @staticmethod
    def get_by_id(db: Session, filter_id: int) -> CatalogFilter | None:
        return db.scalar(select(CatalogFilter).where(CatalogFilter.id == filter_id))

    @staticmethod
    def get_by_key(db: Session, key: str) -> CatalogFilter | None:
        normalized = key.strip().lower()
        return db.scalar(
            select(CatalogFilter).where(func.lower(CatalogFilter.key) == normalized)
        )

    @staticmethod
    def list_filters(
        db: Session, only_active: bool = True
    ) -> list[CatalogFilter]:
        query = select(CatalogFilter)
        if only_active:
            query = query.where(CatalogFilter.is_active.is_(True))
        query = query.order_by(CatalogFilter.sort_order.asc(), CatalogFilter.id.asc())
        return list(db.scalars(query).all())

    @staticmethod
    def create(db: Session, catalog_filter: CatalogFilter) -> CatalogFilter:
        db.add(catalog_filter)
        db.commit()
        db.refresh(catalog_filter)
        return catalog_filter

    @staticmethod
    def save(db: Session, catalog_filter: CatalogFilter) -> CatalogFilter:
        db.commit()
        db.refresh(catalog_filter)
        return catalog_filter

    @staticmethod
    def delete(db: Session, catalog_filter: CatalogFilter) -> None:
        db.delete(catalog_filter)
        db.commit()