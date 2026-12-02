"""Endpoints del Módulo 2: Productos y Categorías (E-011 a E-019)."""

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.schemas.m2_catalogo.catalog_filter import (
    CatalogFilterCreate,
    CatalogFilterResponse,
)
from app.schemas.m2_catalogo.category import (
    CategoryCreate,
    CategoryResponse,
    CategoryUpdate,
)
from app.schemas.m2_catalogo.product import (
    ProductCreate,
    ProductResponse,
    ProductUpdate,
)
from app.services.m2_catalogo.catalog_filter_service import (
    CatalogFilterService,
    CatalogFilterServiceError,
)
from app.services.m2_catalogo.category_service import (
    CategoryDuplicateError,
    CategoryNotFoundError,
    CategoryService,
)
from app.services.m2_catalogo.product_service import (
    ProductDuplicateError,
    ProductInvalidReferenceError,
    ProductNotFoundError,
    ProductService,
)

router = APIRouter(tags=["Módulo 2 - Productos y Categorías"])

ALLOWED_CATEGORY_ROLES = {"SUPER_ADMIN", "ADMIN"}
ALLOWED_PRODUCT_ROLES = {
    "SUPER_ADMIN",
    "ADMIN",
    "WORKER",
    "TRABAJADOR",
    "STAFF",
    "VENDEDOR",
}


def _extract_role_name(current_user) -> str:
    raw_role = (
        current_user.get("role")
        if isinstance(current_user, dict)
        else getattr(current_user, "role", None)
    )
    role_value = raw_role.value if hasattr(raw_role, "value") else str(raw_role or "")
    return role_value.upper()


def _require_category_manager(current_user=Depends(get_current_user)):
    if _extract_role_name(current_user) not in ALLOWED_CATEGORY_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para administrar categorias.",
        )
    return current_user


def _require_product_manager(current_user=Depends(get_current_user)):
    if _extract_role_name(current_user) not in ALLOWED_PRODUCT_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para gestionar productos.",
        )
    return current_user


# ==========================================================================================================================#
@router.get(
    "/api/v1/categorias",
    response_model=list[CategoryResponse],
    status_code=status.HTTP_200_OK,
    summary="E-011 Listar categorias",
)
def list_categories(
    search: str | None = Query(default=None),
    is_active: bool | None = Query(default=True),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """SYS-FR-010 | Publico / Cliente; Vendedor; Administrador | Consultar listado de categorias."""
    return CategoryService.list_categories(
        db=db,
        search=search,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


# ==========================================================================================================================#
@router.post(
    "/api/v1/categorias",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-012 Crear categoria",
)
def create_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_require_category_manager),
):
    """SYS-FR-008 | Administrador | Registrar nueva categoria validando nombre unico."""
    _ = current_user
    try:
        return CategoryService.create_category(db=db, data=data)
    except CategoryDuplicateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


# ==========================================================================================================================#
@router.patch(
    "/api/v1/categorias/{id}",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
    summary="E-013 Editar categoria",
)
def update_category(
    id: int,
    data: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(_require_category_manager),
):
    """SYS-FR-009 | Administrador | Actualizar nombre o descripcion de una categoria."""
    _ = current_user
    try:
        return CategoryService.update_category(db=db, category_id=id, data=data)
    except CategoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except CategoryDuplicateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


# ==========================================================================================================================#
@router.patch(
    "/api/v1/categorias/{id}/desactivar",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
    summary="Desactivar categoria",
)
def deactivate_category(
    id: int,
    db: Session = Depends(get_db),
    current_user=Depends(_require_category_manager),
):
    """SYS-FR-011 | Administrador | Desactivar logicamente una categoria."""
    _ = current_user
    try:
        return CategoryService.deactivate_category(db=db, category_id=id)
    except CategoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


# ==========================================================================================================================#
@router.get(
    "/api/v1/productos",
    response_model=list[ProductResponse],
    status_code=status.HTTP_200_OK,
    summary="E-014 Consultar catálogo de productos",
)
def list_products(
    q: str | None = Query(default=None),
    categoria: str | None = Query(default=None),
    precioMax: float | None = Query(default=None, gt=0),
    disponible: bool | None = Query(default=None),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """SYS-FR-012; SYS-FR-036 | Público / Cliente; Vendedor; Administrador | Catálogo con búsqueda y filtros."""
    return ProductService.list_products(
        db=db,
        q=q,
        categoria=categoria,
        precio_max=precioMax,
        disponible=disponible,
        skip=skip,
        limit=limit,
    )


# ==========================================================================================================================#
@router.get(
    "/api/v1/productos/{id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
    summary="E-015 Detalle de producto",
)
def get_product_detail(
    id: int,
    db: Session = Depends(get_db),
):
    """SYS-FR-012 | Público / Cliente; Vendedor; Administrador | Consultar detalle de un producto."""
    try:
        return ProductService.get_product_by_id(db=db, product_id=id)
    except ProductNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


# ==========================================================================================================================#
@router.post(
    "/api/v1/productos",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-016 Registrar producto",
)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_require_product_manager),
):
    """SYS-FR-005 | Administrador / Trabajador | Registrar accesorio de mostacilla con código único y precio > 0."""
    _ = current_user
    try:
        return ProductService.create_product(db=db, data=data)
    except ProductDuplicateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ProductInvalidReferenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


# ==========================================================================================================================#
@router.patch(
    "/api/v1/productos/{id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
    summary="E-017 Actualizar o suspender producto",
)
def update_product(
    id: int,
    data: ProductUpdate,
    db: Session = Depends(get_db),
    current_user=Depends(_require_product_manager),
):
    """SYS-FR-006; SYS-FR-007 | Administrador / Trabajador | Actualizar datos o suspender lógicamente un producto."""
    _ = current_user
    try:
        return ProductService.update_product(db=db, product_id=id, data=data)
    except ProductNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except ProductDuplicateError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc
    except ProductInvalidReferenceError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


# ==========================================================================================================================#
@router.get(
    "/api/v1/filtros",
    response_model=list[CatalogFilterResponse],
    status_code=status.HTTP_200_OK,
    summary="E-018 Consultar filtros del catálogo",
)
def list_catalog_filters(
    only_active: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    """SYS-FR-036 | Público / Cliente; Administrador | Consultar criterios y opciones de filtrado."""
    return CatalogFilterService.list_filters(db=db, only_active=only_active)


# ==========================================================================================================================#
@router.post(
    "/api/v1/filtros",
    response_model=CatalogFilterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-019 Administrar filtros del catálogo",
)
def manage_catalog_filters(
    data: CatalogFilterCreate,
    db: Session = Depends(get_db),
    current_user=Depends(_require_category_manager),
):
    """SYS-FR-036 | Administrador | Administrar configuración de filtros del catálogo."""
    _ = current_user
    try:
        return CatalogFilterService.upsert_filter(db=db, data=data)
    except CatalogFilterServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


# ==========================================================================================================================#