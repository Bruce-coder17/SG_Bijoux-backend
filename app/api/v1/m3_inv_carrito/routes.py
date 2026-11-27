"""Endpoints del Módulo 3: Inventario y Carrito (E-020 a E-027)."""

from fastapi import APIRouter, status

router = APIRouter(tags=["Módulo 3 - Inventario y Carrito"])


@router.get("/api/v1/inventario", status_code=status.HTTP_200_OK, summary="E-020 Consultar inventario")
def get_inventory(productoId: int | None = None) -> dict[str, object]:
    """SYS-FR-013; SYS-FR-014 | Público / Cliente; Vendedor; Administrador | Existencias y disponibilidad."""
    return {"endpoint": "E-020", "productoId": productoId, "status": "pendiente_implementacion"}


@router.get("/api/v1/carrito", status_code=status.HTTP_200_OK, summary="E-021 Consultar carrito activo")
def get_cart() -> dict[str, str]:
    """SYS-FR-016; SYS-FR-017 | Cliente | Consultar ítems, selección actual y subtotal en COP."""
    return {"endpoint": "E-021", "status": "pendiente_implementacion"}


@router.post("/api/v1/carrito/items", status_code=status.HTTP_201_CREATED, summary="E-022 Agregar ítem al carrito")
def add_cart_item() -> dict[str, str]:
    """SYS-FR-016 | Cliente | Agregar unidad de un producto activo con stock disponible al carrito."""
    return {"endpoint": "E-022", "status": "pendiente_implementacion"}


@router.patch("/api/v1/carrito/items/{id}", status_code=status.HTTP_200_OK, summary="E-023 Actualizar ítem del carrito")
def update_cart_item(id: int) -> dict[str, str]:
    """SYS-FR-017 | Cliente | Modificar cantidad o estado de selección de un ítem del carrito."""
    return {"endpoint": "E-023", "id": str(id), "status": "pendiente_implementacion"}


@router.delete("/api/v1/carrito/items/{id}", status_code=status.HTTP_204_NO_CONTENT, summary="E-024 Eliminar ítem del carrito")
def delete_cart_item(id: int) -> None:
    """SYS-FR-017 | Cliente | Eliminar un ítem del carrito activo del cliente."""
    _ = id
    return None


@router.post("/api/v1/pedidos", status_code=status.HTTP_201_CREATED, summary="E-025 Crear pedido desde carrito")
def create_order_from_cart() -> dict[str, str]:
    """SYS-FR-016; SYS-FR-017 | Cliente | Confirmar orden desde los ítems marcados del carrito."""
    return {"endpoint": "E-025", "status": "pendiente_implementacion"}


@router.put("/api/v1/pedidos/{id}/envio", status_code=status.HTTP_200_OK, summary="E-026 Registrar o confirmar envío")
def upsert_order_shipping(id: int) -> dict[str, str]:
    """SYS-FR-015; SYS-FR-022 | Cliente propietario | Registrar o confirmar dirección y datos de envío."""
    return {"endpoint": "E-026", "id": str(id), "status": "pendiente_implementacion"}


@router.get("/api/v1/pedidos/{id}/envio", status_code=status.HTTP_200_OK, summary="E-027 Consultar envío del pedido")
def get_order_shipping(id: int) -> dict[str, str]:
    """SYS-FR-022 | Cliente propietario; Vendedor | Consultar información y estado del envío."""
    return {"endpoint": "E-027", "id": str(id), "status": "pendiente_implementacion"}