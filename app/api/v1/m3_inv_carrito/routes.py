"""Endpoints del Módulo 3: Inventario y Carrito (E-020 a E-027)."""

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.m2_catalogo.category import Category
from app.models.m2_catalogo.product import Product

from app.api.dependencies import get_current_user
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona
from app.schemas.m3_inv_carrito.schemas import (
    CartItemAddRequest,
    CartItemUpdateRequest,
    CartResponse,
    InventoryItemResponse,
    OrderResponse,
    OrderShippingResponse,
    OrderShippingUpsertRequest,
)
from app.services.m3_inv_carrito.cart_order_service import (
    CartOrderService,
    M3ForbiddenError,
    M3NotFoundError,
    M3StockError,
)

router = APIRouter(tags=["Módulo 3 - Inventario y Carrito"])


def _get_role_name(user: Persona) -> str:
    if user.rol and user.rol.nombre_rol:
        return user.rol.nombre_rol.upper()
    return ""


def _raise_http_error(exc: Exception) -> None:
    if isinstance(exc, M3NotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    if isinstance(exc, M3StockError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if isinstance(exc, M3ForbiddenError):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.get(
    "/api/v1/inventario",
    response_model=list[InventoryItemResponse],
    status_code=status.HTTP_200_OK,
    summary="E-020 Consultar inventario",
)
def get_inventory(
    productoId: int | None = Query(default=None),
    soloDisponibles: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> list[InventoryItemResponse]:
    """SYS-FR-013; SYS-FR-014 | Público / Cliente; Vendedor; Administrador | Existencias y disponibilidad."""
    try:
        return CartOrderService.get_inventory(
            db=db,
            producto_id=productoId,
            solo_disponibles=soloDisponibles,
        )
    except Exception as exc:
        _raise_http_error(exc)


@router.get(
    "/api/v1/carrito",
    response_model=CartResponse,
    status_code=status.HTTP_200_OK,
    summary="E-021 Consultar carrito activo",
)
def get_cart(
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
) -> CartResponse:
    """SYS-FR-016; SYS-FR-017 | Cliente | Consultar ítems, selección actual y subtotal en COP."""
    try:
        return CartOrderService.get_cart(db=db, user_id=current_user.id_persona)
    except Exception as exc:
        _raise_http_error(exc)


@router.post(
    "/api/v1/carrito/items",
    response_model=CartResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-022 Agregar ítem al carrito",
)
def add_cart_item(
    payload: CartItemAddRequest,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
) -> CartResponse:
    """SYS-FR-016 | Cliente | Agregar unidad de un producto activo con stock disponible al carrito."""
    try:
        return CartOrderService.add_cart_item(
            db=db, user_id=current_user.id_persona, payload=payload
        )
    except Exception as exc:
        _raise_http_error(exc)


@router.patch(
    "/api/v1/carrito/items/{id}",
    response_model=CartResponse,
    status_code=status.HTTP_200_OK,
    summary="E-023 Actualizar ítem del carrito",
)
def update_cart_item(
    id: int,
    payload: CartItemUpdateRequest,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
) -> CartResponse:
    """SYS-FR-017 | Cliente | Modificar cantidad o estado de selección de un ítem del carrito."""
    try:
        return CartOrderService.update_cart_item(
            db=db, user_id=current_user.id_persona, item_id=id, payload=payload
        )
    except Exception as exc:
        _raise_http_error(exc)


@router.delete(
    "/api/v1/carrito/items/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="E-024 Eliminar ítem del carrito",
)
def delete_cart_item(
    id: int,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
) -> None:
    """SYS-FR-017 | Cliente | Eliminar un ítem del carrito activo del cliente."""
    try:
        CartOrderService.delete_cart_item(
            db=db, user_id=current_user.id_persona, item_id=id
        )
    except Exception as exc:
        _raise_http_error(exc)


@router.post(
    "/api/v1/pedidos",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-025 Crear pedido desde carrito",
)
def create_order_from_cart(
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
) -> OrderResponse:
    """SYS-FR-016; SYS-FR-017 | Cliente | Confirmar orden desde los ítems marcados del carrito."""
    try:
        return CartOrderService.create_order_from_cart(
            db=db, user_id=current_user.id_persona
        )
    except Exception as exc:
        _raise_http_error(exc)


@router.put(
    "/api/v1/pedidos/{id}/envio",
    response_model=OrderShippingResponse,
    status_code=status.HTTP_200_OK,
    summary="E-026 Registrar o confirmar envío",
)
def upsert_order_shipping(
    id: int,
    payload: OrderShippingUpsertRequest,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
) -> OrderShippingResponse:
    """SYS-FR-015; SYS-FR-022 | Cliente propietario | Registrar o confirmar dirección y datos de envío."""
    try:
        return CartOrderService.upsert_order_shipping(
            db=db,
            order_id=id,
            user_id=current_user.id_persona,
            role_name=_get_role_name(current_user),
            payload=payload,
        )
    except Exception as exc:
        _raise_http_error(exc)


@router.get(
    "/api/v1/pedidos/{id}/envio",
    response_model=OrderShippingResponse,
    status_code=status.HTTP_200_OK,
    summary="E-027 Consultar envío del pedido",
)
def get_order_shipping(
    id: int,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
) -> OrderShippingResponse:
    """SYS-FR-022 | Cliente propietario; Vendedor | Consultar información y estado del envío."""
    try:
        return CartOrderService.get_order_shipping(
            db=db,
            order_id=id,
            user_id=current_user.id_persona,
            role_name=_get_role_name(current_user),
        )
    except Exception as exc:
        _raise_http_error(exc)

ALLOWED_ADMIN_ROLES = {"SUPER_ADMIN", "ADMIN", "ADMINISTRADOR"}


@router.delete(
    "/api/v1/inventario/productos/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar producto desde Módulo 3",
)
def delete_inventory_product(
    id: int,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
):
    if _get_role_name(current_user) not in ALLOWED_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para eliminar productos.",
        )

    producto = db.get(Product, id)
    if not producto:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Producto no encontrado.",
        )

    try:
        db.delete(producto)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar porque el producto tiene pedidos o carritos asociados. Márcalo como No disponible.",
        ) from exc


@router.delete(
    "/api/v1/inventario/categorias/{id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar categoría desde Módulo 3",
)
def delete_inventory_category(
    id: int,
    db: Session = Depends(get_db),
    current_user: Persona = Depends(get_current_user),
):
    if _get_role_name(current_user) not in ALLOWED_ADMIN_ROLES:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para eliminar categorías.",
        )

    categoria = db.get(Category, id)
    if not categoria:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Categoría no encontrada.",
        )

    try:
        db.delete(categoria)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="No se puede eliminar la categoría porque tiene productos asociados.",
        ) from exc