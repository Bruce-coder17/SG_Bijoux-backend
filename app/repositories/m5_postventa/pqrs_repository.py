from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.m5_postventa.pqrs import Pqrs  # Ajusta al nombre real de tu modelo
from app.models.ventas.pedido import Pedido  # Ajusta al nombre real de tu modelo de pedido


class PqrsRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_pedido_del_cliente(self, pedido_id: int, cliente_id: int) -> Pedido | None:
        stmt = select(Pedido).where(
            Pedido.id == pedido_id,
            Pedido.cliente_id == cliente_id,
        )
        return self.db.scalar(stmt)

    def crear(self, data: dict) -> Pqrs:
        pqrs = Pqrs(**data)
        self.db.add(pqrs)
        self.db.commit()
        self.db.refresh(pqrs)
        return pqrs

    def listar_por_cliente(self, cliente_id: int) -> list[Pqrs]:
        stmt = (
            select(Pqrs)
            .where(Pqrs.cliente_id == cliente_id)
            .order_by(Pqrs.id.desc())
        )
        return list(self.db.scalars(stmt).all())

    def listar_todos(self) -> list[Pqrs]:
        stmt = select(Pqrs).order_by(Pqrs.id.desc())
        return list(self.db.scalars(stmt).all())