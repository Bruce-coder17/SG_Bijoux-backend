from decimal import Decimal
from uuid import uuid4
from sqlalchemy.orm import Session

from app.models.m5_postventa import Comprobante
from app.repositories.m5_postventa import ComprobanteRepository
from app.schemas.m5_postventa import ComprobanteCreate


class ComprobanteService:
    def __init__(self, db: Session) -> None:
        self.repo = ComprobanteRepository(db)

    def generar_comprobante(
        self,
        data: ComprobanteCreate,
        cliente_id: int,
        total_pagado: Decimal,
    ) -> Comprobante:
        existente = self.repo.obtener_por_venta_id(data.venta_id)
        if existente is not None:
            return existente

        numero = f"CMP-{uuid4().hex[:8].upper()}"
        nuevo_comprobante = Comprobante(
            numero_comprobante=numero,
            venta_id=data.venta_id,
            cliente_id=cliente_id,
            total_pagado=total_pagado,
            metodo_pago=data.metodo_pago,
            estado="emitido",
        )
        return self.repo.crear(nuevo_comprobante)

    def listar_comprobantes_cliente(self, cliente_id: int) -> list[Comprobante]:
        return self.repo.listar_por_cliente(cliente_id)