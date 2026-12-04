from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.repositories.m5_postventa.reportes_repository import (
    fetch_order_items_for_report,
    resolve_product_cost,
)


class RangoFechasReporteInvalidoError(ValueError):
    """Error cuando fecha_inicio es mayor que fecha_fin."""


def generar_reporte_ventas(
    db: Session,
    fecha_inicio: str | None = None,
    fecha_fin: str | None = None,
    product_id: int | None = None,
    category_id: int | None = None,
) -> dict:
    """Genera el reporte consolidado de ventas, costos, utilidad y top productos."""
    f_ini = date.fromisoformat(fecha_inicio) if fecha_inicio else None
    f_fin = date.fromisoformat(fecha_fin) if fecha_fin else None

    if f_ini and f_fin and f_ini > f_fin:
        raise RangoFechasReporteInvalidoError(
            "La fecha inicial no puede ser mayor que la fecha final."
        )

    rows = fetch_order_items_for_report(
        db=db,
        fecha_inicio=fecha_inicio,
        fecha_fin=fecha_fin,
        product_id=product_id,
        category_id=category_id,
    )

    if not rows:
        return {
            "fecha_inicio": f_ini,
            "fecha_fin": f_fin,
            "product_id": product_id,
            "category_id": category_id,
            "sin_movimientos": True,
            "total_pedidos": 0,
            "unidades_vendidas": 0,
            "ingresos_totales": Decimal("0.00"),
            "costos_totales": Decimal("0.00"),
            "ganancia_perdida_neta": Decimal("0.00"),
            "productos_mas_vendidos": [],
        }

    pedidos_vistos: set[int] = set()
    unidades_totales = 0
    ingresos_totales = Decimal("0.00")
    costos_totales = Decimal("0.00")
    por_producto: dict[int, dict] = {}

    for order, item, product in rows:
        pedidos_vistos.add(order.id)
        cantidad = int(item.quantity or 0)
        ingreso_linea = (
            Decimal(str(item.line_total))
            if item.line_total is not None
            else Decimal(str(item.unit_price)) * Decimal(cantidad)
        )
        costo_unitario = resolve_product_cost(product, item)
        costo_linea = costo_unitario * Decimal(cantidad)

        unidades_totales += cantidad
        ingresos_totales += ingreso_linea
        costos_totales += costo_linea

        entry = por_producto.get(product.id)
        if entry is None:
            entry = {
                "product_id": product.id,
                "product_name": item.product_name or product.name,
                "cantidad_vendida": 0,
                "ingresos": Decimal("0.00"),
                "costos": Decimal("0.00"),
                "ganancia_neta": Decimal("0.00"),
            }
            por_producto[product.id] = entry

        entry["cantidad_vendida"] += cantidad
        entry["ingresos"] += ingreso_linea
        entry["costos"] += costo_linea
        entry["ganancia_neta"] = entry["ingresos"] - entry["costos"]

    ranking = sorted(
        por_producto.values(),
        key=lambda x: (x["cantidad_vendida"], x["ingresos"]),
        reverse=True,
    )

    return {
        "fecha_inicio": f_ini,
        "fecha_fin": f_fin,
        "product_id": product_id,
        "category_id": category_id,
        "sin_movimientos": False,
        "total_pedidos": len(pedidos_vistos),
        "unidades_vendidas": unidades_totales,
        "ingresos_totales": ingresos_totales,
        "costos_totales": costos_totales,
        "ganancia_perdida_neta": ingresos_totales - costos_totales,
        "productos_mas_vendidos": ranking,
    }