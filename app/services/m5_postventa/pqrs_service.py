from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.repositories.m5_postventa.pqrs_repository import PqrsRepository
from app.schemas.m5_postventa.pqrs_schema import PqrsCreate


class PqrsService:
    def __init__(self, db: Session) -> None:
        self.repo = PqrsRepository(db)

    def registrar_pqrs(self, payload: PqrsCreate, current_user) -> object:
        rol = getattr(current_user, "rol", None)
        if rol != "CLIENTE":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Solo los clientes pueden registrar PQRS.",
            )

        if payload.pedido_id is not None:
            pedido = self.repo.get_pedido_del_cliente(
                pedido_id=payload.pedido_id,
                cliente_id=current_user.id,
            )
            if not pedido:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="El pedido vinculado no existe o no pertenece al cliente.",
                )

        return self.repo.crear(
            {
                "cliente_id": current_user.id,
                "tipo": payload.tipo.value,
                "asunto": payload.asunto.strip(),
                "descripcion": payload.descripcion.strip(),
                "pedido_id": payload.pedido_id,
                "estado": "ABIERTA",
            }
        )

    def listar_pqrs(self, current_user) -> list[object]:
        rol = getattr(current_user, "rol", None)
        if rol == "CLIENTE":
            return self.repo.listar_por_cliente(current_user.id)
        if rol == "VENDEDOR":
            return self.repo.listar_todos()

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No tienes permisos para consultar PQRS.",
        )