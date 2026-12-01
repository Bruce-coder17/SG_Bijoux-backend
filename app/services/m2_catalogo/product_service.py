from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.m2_catalogo.product import Product
from app.repositories.m2_catalogo.category_repository import CategoryRepository
from app.repositories.m2_catalogo.product_repository import ProductRepository
from app.schemas.m2_catalogo.product import ProductCreate


class ProductServiceError(Exception):
    """Error base de reglas de negocio en productos."""


class ProductDuplicateError(ProductServiceError):
    """Error cuando ya existe un producto con el mismo codigo."""


class ProductInvalidReferenceError(ProductServiceError):
    """Error cuando la categoria asociada no existe o no esta activa."""


class ProductService:
    @staticmethod
    def create_product(db: Session, data: ProductCreate) -> Product:
        if ProductRepository.get_by_sku(db, data.sku) is not None:
            raise ProductDuplicateError("Ya existe un producto con ese codigo.")

        category = CategoryRepository.get_by_id(db, data.category_id)
        if category is None or not category.is_active:
            raise ProductInvalidReferenceError(
                "La categoria indicada no existe o no esta activa."
            )

        product = Product(
            sku=data.sku,
            name=data.name,
            description=data.description,
            price=data.price,
            stock=data.stock,
            category_id=data.category_id,
            image_url=data.image_url,
            is_active=True,
        )
        try:
            return ProductRepository.create(db, product)
        except IntegrityError as exc:
            db.rollback()
            raise ProductDuplicateError(
                "No fue posible registrar el producto por conflicto de datos."
            ) from exc
        except SQLAlchemyError:
            db.rollback()
            raise