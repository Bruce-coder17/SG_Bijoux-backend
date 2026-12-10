from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models.m2_catalogo.catalog_filter import CatalogFilter
from app.repositories.m2_catalogo.catalog_filter_repository import CatalogFilterRepository
from app.repositories.m2_catalogo.category_repository import CategoryRepository
from app.schemas.m2_catalogo.catalog_filter import CatalogFilterCreate


class CatalogFilterServiceError(ConflictError):
    """Error base de reglas de negocio en filtros del catalogo."""


class CatalogFilterNotFoundError(NotFoundError):
    """Error cuando el filtro solicitado no existe."""


class CatalogFilterService:
    @staticmethod
    def list_filters(
        db: Session, only_active: bool = True
    ) -> list[CatalogFilter]:
        filters = CatalogFilterRepository.list_filters(db, only_active=only_active)
        if filters:
            return filters

        categories = CategoryRepository.list_categories(db, is_active=True, limit=100)
        now = datetime.now(timezone.utc)
        return [
            CatalogFilter(
                id=0,
                key="categoria",
                label="Categoria",
                filter_type="select",
                options=[c.name for c in categories],
                is_active=True,
                sort_order=1,
                created_at=now,
                updated_at=now,
            ),
            CatalogFilter(
                id=0,
                key="precio_max",
                label="Precio maximo",
                filter_type="range",
                options={"min": 0, "step": 1000},
                is_active=True,
                sort_order=2,
                created_at=now,
                updated_at=now,
            ),
            CatalogFilter(
                id=0,
                key="disponible",
                label="Disponibilidad",
                filter_type="boolean",
                options=["true", "false"],
                is_active=True,
                sort_order=3,
                created_at=now,
                updated_at=now,
            ),
        ]

    @staticmethod
    def upsert_filter(
        db: Session, data: CatalogFilterCreate
    ) -> tuple[CatalogFilter, bool]:
        existing = CatalogFilterRepository.get_by_key(db, data.key)
        try:
            if existing is None:
                catalog_filter = CatalogFilter(
                    key=data.key,
                    label=data.label,
                    filter_type=data.filter_type,
                    options=data.options,
                    is_active=data.is_active,
                    sort_order=data.sort_order,
                )
                return CatalogFilterRepository.create(db, catalog_filter), True

            existing.label = data.label
            existing.filter_type = data.filter_type
            existing.options = data.options
            existing.is_active = data.is_active
            existing.sort_order = data.sort_order
            return CatalogFilterRepository.save(db, existing), False
        except IntegrityError as exc:
            db.rollback()
            raise CatalogFilterServiceError(
                "No fue posible guardar la configuracion del filtro."
            ) from exc
        except SQLAlchemyError:
            db.rollback()
            raise

    @staticmethod
    def delete_filter(db: Session, filter_id: int) -> None:
        catalog_filter = CatalogFilterRepository.get_by_id(db, filter_id)
        if catalog_filter is None:
            raise CatalogFilterNotFoundError("El filtro solicitado no existe.")
        try:
            CatalogFilterRepository.delete(db, catalog_filter)
        except SQLAlchemyError:
            db.rollback()
            raise