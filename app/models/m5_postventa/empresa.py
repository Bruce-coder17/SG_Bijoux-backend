from sqlalchemy import Column, DateTime, Integer, JSON, func
from app.infrastructure.database.base import Base


class EmpresaConfig(Base):
    __tablename__ = "empresa_config"

    id = Column(Integer, primary_key=True, default=1)
    sobre_nosotros = Column(JSON, nullable=True)
    footer = Column(JSON, nullable=True)
    actualizado_en = Column(DateTime, server_default=func.now(), onupdate=func.now())