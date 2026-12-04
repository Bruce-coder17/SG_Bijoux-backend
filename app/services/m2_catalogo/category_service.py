from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.models.m2_catalogo.category import Category
from app.repositories.m2_catalogo.category_repository import CategoryRepository
from app.schemas.m2_catalogo.category import CategoryCreate, CategoryUpdate


class CategoryServiceError(AppError):
    """Error base de reglas de negocio en categorias."""


class CategoryNotFoundError(NotFoundError, CategoryServiceError):
    """Error cuando la categoria solicitada no existe."""


class CategoryDuplicateError(ConflictError, CategoryServiceError):
    """Error cuando ya existe una categoria con el mismo nombre."""


class CategoryInUseError(ConflictError, CategoryServiceError):
    """Error cuando se intenta desactivar una categoria con productos activos."""


class CategoryService:
    @staticmethod
    def create_category(db: Session, data: CategoryCreate) -> Category:
        if CategoryRepository.get_by_name(db, data.name) is not None:
            raise CategoryDuplicateError("Ya existe una categoria con ese nombre.")

        category = Category(
            name=data.name,
            description=data.description,
            is_active=True,
        )
        try:
            return CategoryRepository.create(db, category)
        except IntegrityError as exc:
            db.rollback()
            raise CategoryDuplicateError(
                "No fue posible registrar la categoria por nombre duplicado."
            ) from exc
        except SQLAlchemyError:
            db.rollback()
            raise

    @staticmethod
    def _ensure_can_deactivate(db: Session, category_id: int) -> None:
        active_count = CategoryRepository.count_active_products(db, category_id)
        if active_count > 0:
            raise CategoryInUseError(
                f"No se puede desactivar la categoria porque tiene {active_count} producto(s) activo(s) asociado(s). Reasignelos primero."
            )

    @staticmethod
    def update_category(
        db: Session, category_id: int, data: CategoryUpdate
    ) -> Category:
        category = CategoryRepository.get_by_id(db, category_id)
        if category is None:
            raise CategoryNotFoundError("La categoria solicitada no existe.")

        changes = data.model_dump(exclude_unset=True)
        if "name" in changes and changes["name"] is not None:
            existing = CategoryRepository.get_by_name(db, changes["name"])
            if existing is not None and existing.id != category.id:
                raise CategoryDuplicateError(
                    "Ya existe otra categoria con ese nombre."
                )

        if changes.get("is_active") is False and category.is_active:
            CategoryService._ensure_can_deactivate(db, category.id)

        for field, value in changes.items():
            setattr(category, field, value)

        try:
            return CategoryRepository.save(db, category)
        except IntegrityError as exc:
            db.rollback()
            raise CategoryDuplicateError(
                "No fue posible actualizar la categoria por conflicto de datos."
            ) from exc
        except SQLAlchemyError:
            db.rollback()
            raise

    @staticmethod
    def list_categories(
        db: Session,
        search: str | None = None,
        is_active: bool | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Category]:
        return CategoryRepository.list_categories(
            db=db,
            search=search,
            is_active=is_active,
            skip=skip,
            limit=limit,
        )

    @staticmethod
    def deactivate_category(db: Session, category_id: int) -> Category:
        category = CategoryRepository.get_by_id(db, category_id)
        if category is None:
            raise CategoryNotFoundError("La categoria solicitada no existe.")

        if category.is_active is False:
            return category

        CategoryService._ensure_can_deactivate(db, category.id)
        category.is_active = False
        try:
            return CategoryRepository.save(db, category)
        except SQLAlchemyError:
            db.rollback()
            raise