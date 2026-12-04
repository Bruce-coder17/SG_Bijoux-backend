from datetime import datetime
from decimal import Decimal
from sqlalchemy import DateTime, ForeignKey, Index, Integer, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class Comprobante(Base):
    __tablename__ = "comprobantes"
    __table_args__ = (
        Index("ix_comprobantes_cliente_fecha", "cliente_id", "fecha_emision"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    numero_comprobante: Mapped[str] = mapped_column(String(50), nullable=False, unique=True)
    venta_id: Mapped[int] = mapped_column(Integer, ForeignKey("orders.id"), nullable=False)
    cliente_id: Mapped[int] = mapped_column(Integer, ForeignKey("personas.id_persona"), nullable=False)
    total_pagado: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    metodo_pago: Mapped[str] = mapped_column(String(50), nullable=False)
    estado: Mapped[str] = mapped_column(String(30), nullable=False, default="emitido")
    fecha_emision: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, server_default=func.current_timestamp()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        nullable=False,
        server_default=func.current_timestamp(),
        onupdate=func.current_timestamp(),
    )