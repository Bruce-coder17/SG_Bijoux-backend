from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class ProductoMasVendidoItem(BaseModel):
    """Producto incluido en el ranking de más vendidos del período."""

    model_config = ConfigDict(from_attributes=True)

    product_id: int
    product_name: str
    cantidad_vendida: int
    ingresos: Decimal
    costos: Decimal
    ganancia_neta: Decimal


class ReporteVentasResponse(BaseModel):
    """Reporte consolidado de ventas, ingresos, costos y resultados por período."""

    fecha_inicio: date | None = None
    fecha_fin: date | None = None
    product_id: int | None = None
    category_id: int | None = None
    sin_movimientos: bool = False
    total_pedidos: int = 0
    unidades_vendidas: int = 0
    ingresos_totales: Decimal = Decimal("0.00")
    costos_totales: Decimal = Decimal("0.00")
    ganancia_perdida_neta: Decimal = Decimal("0.00")
    productos_mas_vendidos: list[ProductoMasVendidoItem] = []