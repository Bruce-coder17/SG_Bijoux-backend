from decimal import Decimal
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.exceptions import AppError, ConflictError, NotFoundError
from app.models.m2_catalogo.product import Product
from app.repositories.m2_catalogo.category_repository import CategoryRepository
from app.repositories.m2_catalogo.product_repository import ProductRepository
from app.schemas.m2_catalogo.product import ProductCreate, ProductResponse, ProductUpdate


class ProductServiceError(AppError):
    """Error base de reglas de negocio en productos."""


class ProductNotFoundError(NotFoundError, ProductServiceError):
    """Error cuando el producto solicitado no existe."""


class ProductDuplicateError(ConflictError, ProductServiceError):
    """Error cuando ya existe un producto con el mismo codigo."""


class ProductInvalidReferenceError(ProductServiceError):
    """Error cuando la categoria asociada no existe o no esta activa."""


class ProductService:
    @staticmethod
    def to_response(product: Product) -> ProductResponse:
        return ProductResponse(
            id=product.id,
            sku=product.sku,
            name=product.name,
            description=product.description,
            price=product.price,
            cost=product.cost,
            stock=product.stock,
            category_id=product.category_id,
            category_name=product.category.name if product.category else None,
            line=product.line,
            color=product.color,
            size=product.size,
            image_url=product.image_url,
            is_active=product.is_active,
            created_at=product.created_at,
            updated_at=product.updated_at,
        )

    @staticmethod
    def create_product(db: Session, data: ProductCreate) -> ProductResponse:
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
            cost=data.cost,
            stock=data.stock,
            category_id=data.category_id,
            line=data.line,
            color=data.color,
            size=data.size,
            image_url=data.image_url,
            is_active=True,
        )
        try:
            saved = ProductRepository.create(db, product)
            return ProductService.to_response(saved)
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
    ) -> ProductResponse:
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

        try:
            saved = ProductRepository.save(db, product)
            return ProductService.to_response(saved)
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
        incluir_inactivos: bool = False,
        skip: int = 0,
        limit: int = 50,
    ) -> list[ProductResponse]:
        products = ProductRepository.list_products(
            db=db,
            q=q,
            categoria=categoria,
            precio_max=precio_max,
            disponible=disponible,
            incluir_inactivos=incluir_inactivos,
            skip=skip,
            limit=limit,
        )
        return [ProductService.to_response(p) for p in products]

    @staticmethod
    def get_product_by_id(
        db: Session, product_id: int, incluir_inactivos: bool = False
    ) -> ProductResponse:
        product = ProductRepository.get_by_id(db, product_id)
        if product is None or (not incluir_inactivos and not product.is_active):
            raise ProductNotFoundError("El producto solicitado no existe.")
        return ProductService.to_response(product)