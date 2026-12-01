from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.m2_catalogo.category import Category
from app.repositories.m2_catalogo.category_repository import CategoryRepository
from app.schemas.m2_catalogo.category import CategoryCreate


class CategoryServiceError(Exception):
    """Error base de reglas de negocio en categorias."""


class CategoryDuplicateError(CategoryServiceError):
    """Error cuando ya existe una categoria con el mismo nombre."""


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