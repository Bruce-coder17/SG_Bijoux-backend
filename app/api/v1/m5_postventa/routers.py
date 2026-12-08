from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.core.security_deps import require_roles
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona, Usuario
from app.schemas.m5_postventa.compras import CompraHistorialResponse
from app.schemas.m5_postventa.postventa import (
    DevolucionCreateRequest,
    DevolucionGestionarRequest,
    DevolucionResponse,
    PqrsCreateRequest,
    PqrsGestionarRequest,
    PqrsResponse,
)
from app.schemas.m5_postventa.reportes import ReporteVentasResponse
from app.services.m5_postventa.compras_service import (
    FiltroFechaInvalidoError,
    consultar_mis_compras,
)
from app.services.m5_postventa.postventa_service import (
    CompraOProductoNoEncontradoError,
    DevolucionNoElegibleError,
    DevolucionNoEncontradaError,
    DevolucionYaGestionadaError,
    PedidoNoEncontradoError,
    PqrsBloqueadaError,
    PqrsNoEncontradaError,
    gestionar_devolucion,
    gestionar_pqrs,
    listar_devoluciones_por_rol,
    listar_pqrs_por_rol,
    registrar_pqrs,
    solicitar_devolucion,
)
from app.services.m5_postventa.reportes_service import (
    RangoFechasReporteInvalidoError,
    generar_reporte_ventas,
)

from app.api.dependencies import get_current_session_and_user
from app.models.m1_auth_users.user_session import UserSession
from app.schemas.m5_postventa.empresa import EmpresaOut, EmpresaUpdate
from app.services.m5_postventa.empresa_service import EmpresaService

router = APIRouter(tags=["Módulo 5 - Comprobantes y Postventa"])

def _verificar_super_admin(
    session_and_user: tuple[UserSession, object] = Depends(get_current_session_and_user),
):
    _, persona = session_and_user
    rol_obj = getattr(persona, "rol", None)
    nombre_rol = str(
        getattr(rol_obj, "nombre_rol", None)
        or getattr(rol_obj, "nombre", None)
        or getattr(rol_obj, "name", None)
        or ""
    ).upper()

    if nombre_rol != "SUPER_ADMIN":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo SUPER_ADMIN puede editar la información institucional.",
        )
    return session_and_user


@router.get(
    "/api/v1/empresa",
    response_model=EmpresaOut,
    status_code=status.HTTP_200_OK,
    summary="E-044 Consultar información institucional pública",
)
def get_empresa(db: Session = Depends(get_db)) -> EmpresaOut:
    """SYS-FR-35 | Público | Devuelve Sobre nosotros y datos del footer."""
    return EmpresaService(db).obtener_empresa()


@router.patch(
    "/api/v1/empresa",
    response_model=EmpresaOut,
    status_code=status.HTTP_200_OK,
    summary="E-045 Actualizar información institucional",
    dependencies=[Depends(_verificar_super_admin)],
)
def patch_empresa(payload: EmpresaUpdate, db: Session = Depends(get_db)) -> EmpresaOut:
    """SYS-FR-35 | SUPER_ADMIN | Actualiza Sobre nosotros y datos del footer."""
    return EmpresaService(db).actualizar_empresa(payload)


def _validar_formato_fecha(fecha: str | None, nombre_campo: str) -> str | None:
    if fecha is None:
        return None
    try:
        datetime.strptime(fecha, "%Y-%m-%d")
        return fecha
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=f"El parámetro {nombre_campo} debe tener formato YYYY-MM-DD.",
        ) from exc


@router.get(
    "/api/v1/compras/mias",
    response_model=list[CompraHistorialResponse],
    status_code=status.HTTP_200_OK,
    summary="E-036 Consultar historial de compras propio",
)
def get_mis_compras(
    estado: str | None = Query(default=None),
    fecha_inicio: str | None = Query(default=None),
    fecha_fin: str | None = Query(default=None),
    current_auth: tuple[Usuario, Persona, str, str] = Depends(require_roles("CLIENTE")),
    db: Session = Depends(get_db),
) -> list[CompraHistorialResponse]:
    """SYS-FR-028 | Cliente | Devuelve solo las compras asociadas al cliente autenticado."""
    _, persona, _, _ = current_auth
    f_ini = _validar_formato_fecha(fecha_inicio, "fecha_inicio")
    f_fin = _validar_formato_fecha(fecha_fin, "fecha_fin")

    try:
        compras = consultar_mis_compras(
            db=db,
            user_id=persona.id_persona,
            estado=estado,
            fecha_inicio=f_ini,
            fecha_fin=f_fin,
        )
        return [CompraHistorialResponse(**item) for item in compras]
    except FiltroFechaInvalidoError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.post(
    "/api/v1/pqrs",
    response_model=PqrsResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-037 Registrar PQRS",
)
def crear_pqrs(
    payload: PqrsCreateRequest,
    current_auth: tuple[Usuario, Persona, str, str] = Depends(require_roles("CLIENTE")),
    db: Session = Depends(get_db),
) -> PqrsResponse:
    """SYS-FR-029 | Cliente | Registra una PQRS y devuelve el número/ID de solicitud."""
    _, persona, _, _ = current_auth
    try:
        creada = registrar_pqrs(
            db=db,
            cliente_id=persona.id_persona,
            tipo=payload.tipo,
            asunto=payload.asunto,
            descripcion=payload.descripcion,
            order_id=payload.order_id,
        )
        return PqrsResponse.model_validate(creada)
    except PedidoNoEncontradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/api/v1/pqrs",
    response_model=list[PqrsResponse],
    status_code=status.HTTP_200_OK,
    summary="E-038 Consultar listado de PQRS según rol",
)
def get_pqrs(
    current_auth: tuple[Usuario, Persona, str, str] = Depends(
        require_roles("CLIENTE", "VENDEDOR")
    ),
    db: Session = Depends(get_db),
) -> list[PqrsResponse]:
    """SYS-FR-029; SYS-FR-030 | Cliente / Vendedor | Lista PQRS propias o bandeja."""
    _, persona, rol_codigo, _ = current_auth
    registros = listar_pqrs_por_rol(
        db=db,
        rol=rol_codigo,
        user_id=persona.id_persona,
    )
    return [PqrsResponse.model_validate(item) for item in registros]


@router.patch(
    "/api/v1/pqrs/{pqrs_id}",
    response_model=PqrsResponse,
    status_code=status.HTTP_200_OK,
    summary="E-039 Gestionar PQRS (respuesta y estado)",
)
def patch_pqrs(
    pqrs_id: int,
    payload: PqrsGestionarRequest,
    current_auth: tuple[Usuario, Persona, str, str] = Depends(require_roles("VENDEDOR")),
    db: Session = Depends(get_db),
) -> PqrsResponse:
    """SYS-FR-030 | Vendedor | Registra respuesta y actualiza estado."""
    try:
        actualizada = gestionar_pqrs(
            db=db,
            pqrs_id=pqrs_id,
            respuesta=payload.respuesta,
            estado=payload.estado,
        )
        return PqrsResponse.model_validate(actualizada)
    except PqrsNoEncontradaError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except PqrsBloqueadaError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.post(
    "/api/v1/devoluciones",
    response_model=DevolucionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="E-040 Solicitar devolución",
)
def crear_devolucion(
    payload: DevolucionCreateRequest,
    current_auth: tuple[Usuario, Persona, str, str] = Depends(require_roles("CLIENTE")),
    db: Session = Depends(get_db),
) -> DevolucionResponse:
    """SYS-FR-031 | Cliente | Inicia una solicitud de devolución sobre una compra elegible."""
    _, persona, _, _ = current_auth
    try:
        creada = solicitar_devolucion(
            db=db,
            cliente_id=persona.id_persona,
            order_id=payload.order_id,
            product_id=payload.product_id,
            cantidad=payload.cantidad,
            motivo=payload.motivo,
            evidencia_url=payload.evidencia_url,
        )
        return DevolucionResponse.model_validate(creada)
    except CompraOProductoNoEncontradoError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except DevolucionNoElegibleError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/api/v1/devoluciones",
    response_model=list[DevolucionResponse],
    status_code=status.HTTP_200_OK,
    summary="E-041 Consultar solicitudes de devolución según rol",
)
def get_devoluciones(
    current_auth: tuple[Usuario, Persona, str, str] = Depends(
        require_roles("CLIENTE", "VENDEDOR")
    ),
    db: Session = Depends(get_db),
) -> list[DevolucionResponse]:
    """SYS-FR-031; SYS-FR-032 | Cliente / Vendedor | Lista devoluciones según el rol."""
    _, persona, rol_codigo, _ = current_auth
    registros = listar_devoluciones_por_rol(
        db=db,
        rol=rol_codigo,
        user_id=persona.id_persona,
    )
    return [DevolucionResponse.model_validate(item) for item in registros]


@router.patch(
    "/api/v1/devoluciones/{devolucion_id}",
    response_model=DevolucionResponse,
    status_code=status.HTTP_200_OK,
    summary="E-042 Gestionar devolución (aprobar o rechazar)",
)
def patch_devolucion(
    devolucion_id: int,
    payload: DevolucionGestionarRequest,
    current_auth: tuple[Usuario, Persona, str, str] = Depends(require_roles("VENDEDOR")),
    db: Session = Depends(get_db),
) -> DevolucionResponse:
    """SYS-FR-032 | Vendedor | Registra aprobación o rechazo definitivo con observaciones."""
    try:
        actualizada = gestionar_devolucion(
            db=db,
            devolucion_id=devolucion_id,
            decision=payload.decision,
            observaciones=payload.observaciones,
        )
        return DevolucionResponse.model_validate(actualizada)
    except DevolucionNoEncontradaError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc
    except DevolucionYaGestionadaError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/api/v1/reportes/ventas",
    response_model=ReporteVentasResponse,
    status_code=status.HTTP_200_OK,
    summary="E-043 Consultar reporte consolidado de ventas",
)
def get_reporte_ventas(
    fecha_inicio: str | None = Query(default=None),
    fecha_fin: str | None = Query(default=None),
    product_id: int | None = Query(default=None, gt=0),
    category_id: int | None = Query(default=None, gt=0),
    current_auth: tuple[Usuario, Persona, str, str] = Depends(
        require_roles("ADMINISTRADOR")
    ),
    db: Session = Depends(get_db),
) -> ReporteVentasResponse:
    """SYS-FR-033 | Administrador | Reporte de ventas, ingresos, costos y top productos."""
    f_ini = _validar_formato_fecha(fecha_inicio, "fecha_inicio")
    f_fin = _validar_formato_fecha(fecha_fin, "fecha_fin")
    try:
        reporte = generar_reporte_ventas(
            db=db,
            fecha_inicio=f_ini,
            fecha_fin=f_fin,
            product_id=product_id,
            category_id=category_id,
        )
        return ReporteVentasResponse(**reporte)
    except RangoFechasReporteInvalidoError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc