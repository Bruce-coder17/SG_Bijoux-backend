from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.m2_catalogo.catalog_filter import CatalogFilter
from app.repositories.m2_catalogo.catalog_filter_repository import CatalogFilterRepository
from app.schemas.m2_catalogo.catalog_filter import CatalogFilterCreate


class CatalogFilterServiceError(Exception):
    """Error base de reglas de negocio en filtros del catalogo."""


class CatalogFilterService:
    DEFAULT_FILTERS: list[dict[str, object]] = [
        {
            "key": "categoria",
            "label": "Categoria",
            "filter_type": "select",
            "options": ["Collares", "Pulseras", "Aretes", "Tobilleras"],
            "is_active": True,
            "sort_order": 1,
        },
        {
            "key": "precio_max",
            "label": "Precio maximo",
            "filter_type": "range",
            "options": {"min": 0, "step": 1000},
            "is_active": True,
            "sort_order": 2,
        },
        {
            "key": "disponible",
            "label": "Disponibilidad",
            "filter_type": "boolean",
            "options": [True, False],
            "is_active": True,
            "sort_order": 3,
        },
    ]

    @staticmethod
    def _ensure_defaults(db: Session) -> None:
        existing_any = CatalogFilterRepository.list_filters(db, only_active=False)
        if existing_any:
            return

        for item in CatalogFilterService.DEFAULT_FILTERS:
            catalog_filter = CatalogFilter(
                key=str(item["key"]),
                label=str(item["label"]),
                filter_type=str(item["filter_type"]),
                options=item["options"],  # type: ignore[arg-type]
                is_active=bool(item["is_active"]),
                sort_order=int(item["sort_order"]),
            )
            db.add(catalog_filter)
        db.commit()

    @staticmethod
    def list_filters(
        db: Session, only_active: bool = True
    ) -> list[CatalogFilter]:
        try:
            CatalogFilterService._ensure_defaults(db)
            return CatalogFilterRepository.list_filters(db, only_active=only_active)
        except SQLAlchemyError:
            db.rollback()
            raise

    @staticmethod
    def upsert_filter(
        db: Session, data: CatalogFilterCreate
    ) -> CatalogFilter:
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
                return CatalogFilterRepository.create(db, catalog_filter)

            existing.label = data.label
            existing.filter_type = data.filter_type
            existing.options = data.options
            existing.is_active = data.is_active
            existing.sort_order = data.sort_order
            return CatalogFilterRepository.save(db, existing)
        except IntegrityError as exc:
            db.rollback()
            raise CatalogFilterServiceError(
                "No fue posible guardar la configuracion del filtro."
            ) from exc
        except SQLAlchemyError:
            db.rollback()
            raise