from decimal import Decimal
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.m2_catalogo.product import Product
from app.repositories.m2_catalogo.category_repository import CategoryRepository
from app.repositories.m2_catalogo.product_repository import ProductRepository
from app.schemas.m2_catalogo.product import ProductCreate, ProductUpdate


class ProductServiceError(Exception):
    """Error base de reglas de negocio en productos."""


class ProductNotFoundError(ProductServiceError):
    """Error cuando el producto solicitado no existe."""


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
            is_active=True if data.stock > 0 else False,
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

    @staticmethod
    def update_product(
        db: Session, product_id: int, data: ProductUpdate
    ) -> Product:
        product = ProductRepository.get_by_id(db, product_id)
        if product is None:
            raise ProductNotFoundError("El producto solicitado no existe.")

        changes = data.model_dump(exclude_unset=True)

        if "sku" in changes and changes["sku"] is not None:
            existing = ProductRepository.get_by_sku(db, changes["sku"])
            if existing is not None and existing.id != product.id:
                raise ProductDuplicateError(
                    "Ya existe otro producto con ese codigo."
                )

        if "category_id" in changes and changes["category_id"] is not None:
            category = CategoryRepository.get_by_id(db, changes["category_id"])
            if category is None or not category.is_active:
                raise ProductInvalidReferenceError(
                    "La categoria indicada no existe o no esta activa."
                )

        for field, value in changes.items():
            setattr(product, field, value)

        if product.stock <= 0 and changes.get("is_active") is not True:
            product.is_active = False
        elif product.stock > 0 and changes.get("is_active") is not False:
            product.is_active = True

        try:
            return ProductRepository.save(db, product)
        except IntegrityError as exc:
            db.rollback()
            raise ProductDuplicateError(
                "No fue posible actualizar el producto por conflicto de datos."
            ) from exc
        except SQLAlchemyError:
            db.rollback()
            raise

    @staticmethod
    def list_products(
        db: Session,
        q: str | None = None,
        categoria: str | None = None,
        precio_max: Decimal | float | None = None,
        disponible: bool | None = None,
        skip: int = 0,
        limit: int = 50,
    ) -> list[Product]:
        return ProductRepository.list_products(
            db=db,
            q=q,
            categoria=categoria,
            precio_max=precio_max,
            disponible=disponible,
            skip=skip,
            limit=limit,
        )

    @staticmethod
    def get_product_by_id(db: Session, product_id: int) -> Product:
        product = ProductRepository.get_by_id(db, product_id)
        if product is None:
            raise ProductNotFoundError("El producto solicitado no existe.")
        return product