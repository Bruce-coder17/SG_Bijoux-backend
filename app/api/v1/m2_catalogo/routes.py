"""Endpoints del Módulo 2: Productos y Categorías (E-011 a E-019)."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona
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
    CatalogFilterNotFoundError,
    CatalogFilterService,
    CatalogFilterServiceError,
)
from app.services.m2_catalogo.category_service import (
    CategoryDuplicateError,
    CategoryInUseError,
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

ALLOWED_CATEGORY_ROLES = {"SUPER_ADMIN", "ADMIN", "ADMINISTRADOR"}
ALLOWED_PRODUCT_ROLES = {"SUPER_ADMIN", "ADMIN", "ADMINISTRADOR", "VENDEDOR"}


def _get_role_name(current_user: Persona) -> str:
    if current_user.rol and current_user.rol.nombre_rol:
        return current_user.rol.nombre_rol.strip().upper()
    return ""


def _require_category_manager(
    current_user: Persona = Depends(get_current_user),
) -> Persona:
    if _get_role_name(current_user) not in ALLOWED_CATEGORY_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para administrar categorias.",
        )
    return current_user


def _require_product_manager(
    current_user: Persona = Depends(get_current_user),
) -> Persona:
    if _get_role_name(current_user) not in ALLOWED_PRODUCT_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para gestionar productos.",
        )
    return current_user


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


@router.post(
    "/api/v1/categorias",
    response_model=CategoryResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-012 Crear categoria",
)
def create_category(
    data: CategoryCreate,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(_require_category_manager),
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


@router.patch(
    "/api/v1/categorias/{id}",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
    summary="E-013 Editar o desactivar categoria",
)
def update_category(
    id: int,
    data: CategoryUpdate,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(_require_category_manager),
):
    """SYS-FR-009; SYS-FR-011 | Administrador | Actualizar o desactivar una categoria."""
    _ = current_user
    try:
        return CategoryService.update_category(db=db, category_id=id, data=data)
    except CategoryNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except (CategoryDuplicateError, CategoryInUseError) as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.patch(
    "/api/v1/categorias/{id}/desactivar",
    response_model=CategoryResponse,
    status_code=status.HTTP_200_OK,
    summary="E-013 Desactivar categoria",
)
def deactivate_category(
    id: int,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(_require_category_manager),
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
    except CategoryInUseError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/api/v1/productos",
    response_model=list[ProductResponse],
    status_code=status.HTTP_200_OK,
    summary="E-014 Consultar catalogo de productos",
)
def list_products(
    q: str | None = Query(default=None),
    categoria: str | None = Query(default=None),
    precioMax: float | None = Query(default=None, gt=0),
    disponible: bool | None = Query(default=None),
    incluir_inactivos: bool = Query(default=False),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=50, ge=1, le=100),
    db: Session = Depends(get_db),
):
    """SYS-FR-012; SYS-FR-036 | Publico / Cliente; Vendedor; Administrador | Catalogo con busqueda y filtros."""
    return ProductService.list_products(
        db=db,
        q=q,
        categoria=categoria,
        precio_max=precioMax,
        disponible=disponible,
        incluir_inactivos=incluir_inactivos,
        skip=skip,
        limit=limit,
    )


@router.get(
    "/api/v1/productos/{id}",
    response_model=ProductResponse,
    status_code=status.HTTP_200_OK,
    summary="E-015 Detalle de producto",
)
def get_product_detail(
    id: int,
    incluir_inactivos: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    """SYS-FR-012 | Publico / Cliente; Vendedor; Administrador | Consultar detalle de un producto."""
    try:
        return ProductService.get_product_by_id(
            db=db, product_id=id, incluir_inactivos=incluir_inactivos
        )
    except ProductNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.post(
    "/api/v1/productos",
    response_model=ProductResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-016 Registrar producto",
)
def create_product(
    data: ProductCreate,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(_require_product_manager),
):
    """SYS-FR-005 | Administrador / Vendedor | Registrar accesorio de mostacilla con codigo unico y precio > 0."""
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
    current_user: Persona = Depends(_require_product_manager),
):
    """SYS-FR-006; SYS-FR-007 | Administrador / Vendedor | Actualizar datos o suspender logicamente un producto."""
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


@router.get(
    "/api/v1/filtros",
    response_model=list[CatalogFilterResponse],
    status_code=status.HTTP_200_OK,
    summary="E-018 Consultar filtros del catalogo",
)
def list_catalog_filters(
    only_active: bool = Query(default=True),
    db: Session = Depends(get_db),
):
    """SYS-FR-036 | Publico / Cliente; Administrador | Consultar criterios y opciones de filtrado."""
    return CatalogFilterService.list_filters(db=db, only_active=only_active)


@router.post(
    "/api/v1/filtros",
    response_model=CatalogFilterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-019 Administrar filtros del catalogo",
)
def manage_catalog_filters(
    data: CatalogFilterCreate,
    response: Response,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(_require_category_manager),
):
    """SYS-FR-036 | Administrador | Crear o actualizar criterios de filtrado del catalogo."""
    _ = current_user
    try:
        catalog_filter, created = CatalogFilterService.upsert_filter(db=db, data=data)
        response.status_code = (
            status.HTTP_201_CREATED if created else status.HTTP_200_OK
        )
        return catalog_filter
    except CatalogFilterServiceError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.delete(
    "/api/v1/filtros/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="E-019 Eliminar filtro del catalogo",
)
def delete_catalog_filter(
    id: int,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(_require_category_manager),
):
    """SYS-FR-036 | Administrador | Eliminar criterio de filtrado del catalogo."""
    _ = current_user
    try:
        CatalogFilterService.delete_filter(db=db, filter_id=id)
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except CatalogFilterNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc