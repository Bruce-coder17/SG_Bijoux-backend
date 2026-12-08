from sqlalchemy.orm import Session

from app.models.m1_auth_users.inicio import InicioConfig
from app.models.m2_catalogo import Product


class InicioRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create_config(self) -> InicioConfig:
        config = self.db.query(InicioConfig).order_by(InicioConfig.id.asc()).first()
        if not config:
            config = InicioConfig(
                badge_texto="Nueva Colección 2026",
                hero_titulo="Accesorios hechos a mano que reflejan tu estilo",
                hero_subtitulo="Piezas únicas en mostacilla diseñadas con detalle.",
                hero_imagen_url="",
                precio_desde="$5000",
                novedades_titulo="Diseños únicos para momentos especiales",
                novedades_descripcion=(
                    "Cada joya cuenta una historia. Encuentra la tuya en nuestra "
                    "colección exclusiva."
                ),
                productos_destacados=[],
            )
            self.db.add(config)
            self.db.commit()
            self.db.refresh(config)
        return config

    def update_config(
        self,
        config: InicioConfig,
        data: dict,
        product_ids: list[int],
    ) -> InicioConfig:
        for campo, valor in data.items():
            setattr(config, campo, valor)

        if product_ids:
            productos = self.db.query(Product).filter(Product.id.in_(product_ids)).all()
            por_id = {p.id: p for p in productos}
            faltantes = [pid for pid in product_ids if pid not in por_id]
            if faltantes:
                raise ValueError(f"Productos no encontrados: {faltantes}")
            config.productos_destacados = [por_id[pid] for pid in product_ids]
        else:
            config.productos_destacados = []

        self.db.commit()
        self.db.refresh(config)
        return config