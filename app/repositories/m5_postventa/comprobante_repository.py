from sqlalchemy.orm import Session

from app.models.m5_postventa import Comprobante


class ComprobanteRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def crear(self, comprobante: Comprobante) -> Comprobante:
        self.db.add(comprobante)
        self.db.commit()
        self.db.refresh(comprobante)
        return comprobante

    def obtener_por_venta_id(self, venta_id: int) -> Comprobante | None:
        return (
            self.db.query(Comprobante)
            .filter(Comprobante.venta_id == venta_id)
            .first()
        )

    def listar_por_cliente(self, cliente_id: int) -> list[Comprobante]:
        return (
            self.db.query(Comprobante)
            .filter(Comprobante.cliente_id == cliente_id)
            .order_by(Comprobante.fecha_emision.desc())
            .all()
        )