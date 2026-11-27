"""Endpoints del Módulo 2: Productos y Categorías (E-011 a E-019)."""

from fastapi import APIRouter, status

router = APIRouter(tags=["Módulo 2 - Productos y Categorías"])


@router.get("/api/v1/categorias", status_code=status.HTTP_200_OK, summary="E-011 Listar categorías")
def list_categories() -> dict[str, str]:
    """SYS-FR-010 | Público / Cliente; Vendedor; Administrador | Consultar listado de categorías."""
    return {"endpoint": "E-011", "status": "pendiente_implementacion"}


@router.post("/api/v1/categorias", status_code=status.HTTP_201_CREATED, summary="E-012 Crear categoría")
def create_category() -> dict[str, str]:
    """SYS-FR-008 | Administrador | Registrar nueva categoría validando nombre único."""
    return {"endpoint": "E-012", "status": "pendiente_implementacion"}


@router.patch("/api/v1/categorias/{id}", status_code=status.HTTP_200_OK, summary="E-013 Editar o desactivar categoría")
def update_category(id: int) -> dict[str, str]:
    """SYS-FR-009; SYS-FR-011 | Administrador | Editar o desactivar lógicamente una categoría."""
    return {"endpoint": "E-013", "id": str(id), "status": "pendiente_implementacion"}


@router.get("/api/v1/productos", status_code=status.HTTP_200_OK, summary="E-014 Consultar catálogo de productos")
def list_products(
    q: str | None = None,
    categoria: str | None = None,
    precioMax: float | None = None,
    disponible: bool | None = None,
) -> dict[str, object]:
    """SYS-FR-012; SYS-FR-036 | Público / Cliente; Vendedor; Administrador | Catálogo con búsqueda y filtros."""
    return {
        "endpoint": "E-014",
        "filters": {"q": q, "categoria": categoria, "precioMax": precioMax, "disponible": disponible},
        "status": "pendiente_implementacion",
    }


@router.get("/api/v1/productos/{id}", status_code=status.HTTP_200_OK, summary="E-015 Detalle de producto")
def get_product_detail(id: int) -> dict[str, str]:
    """SYS-FR-012 | Público / Cliente; Vendedor; Administrador | Consultar detalle de un producto."""
    return {"endpoint": "E-015", "id": str(id), "status": "pendiente_implementacion"}


@router.post("/api/v1/productos", status_code=status.HTTP_201_CREATED, summary="E-016 Registrar producto")
def create_product() -> dict[str, str]:
    """SYS-FR-005 | Administrador | Registrar accesorio de mostacilla con código único y precio > 0."""
    return {"endpoint": "E-016", "status": "pendiente_implementacion"}


@router.patch("/api/v1/productos/{id}", status_code=status.HTTP_200_OK, summary="E-017 Actualizar o suspender producto")
def update_product(id: int) -> dict[str, str]:
    """SYS-FR-006; SYS-FR-007 | Administrador | Actualizar datos o suspender lógicamente un producto."""
    return {"endpoint": "E-017", "id": str(id), "status": "pendiente_implementacion"}


@router.get("/api/v1/filtros", status_code=status.HTTP_200_OK, summary="E-018 Consultar filtros del catálogo")
def list_catalog_filters() -> dict[str, str]:
    """SYS-FR-036 | Público / Cliente; Administrador | Consultar criterios y opciones de filtrado."""
    return {"endpoint": "E-018", "status": "pendiente_implementacion"}


@router.post("/api/v1/filtros", status_code=status.HTTP_201_CREATED, summary="E-019 Administrar filtros del catálogo")
def manage_catalog_filters() -> dict[str, str]:
    """SYS-FR-036 | Administrador | Administrar configuración de filtros del catálogo."""
    return {"endpoint": "E-019", "status": "pendiente_implementacion"}