from sqlalchemy.orm import Session
from app.models.m5_postventa.empresa import EmpresaConfig
from app.schemas.m5_postventa.empresa import EmpresaOut, EmpresaUpdate

SOBRE_NOSOTROS_DEFAULT = {
    "titulo": "Sobre SG Bijoux",
    "descripcion": (
        "En SG Bijoux (originalmente llamado Sweet Gift) creemos que cada accesorio "
        "cuenta una historia. Piezas hechas a mano en mostacilla con dedicación y detalle."
    ),
    "historia": (
        "SG Bijoux nació de la pasión por la joyería artesanal y los detalles que "
        "acompañan los momentos especiales."
    ),
    "stat1Numero": "100%",
    "stat1Etiqueta": "Hecho a mano",
    "stat2Numero": "+50",
    "stat2Etiqueta": "Diseños únicos",
    "stat3Numero": "2026",
    "stat3Etiqueta": "Colección actual",
    "mision": "Crear accesorios únicos hechos a mano que resalten la identidad de cada persona.",
    "vision": "Consolidarnos como referente de bisutería artesanal en mostacilla.",
    "valores": "Autenticidad • Dedicación • Calidad artesanal • Cercanía",
}


class EmpresaService:
    def __init__(self, db: Session):
        self.db = db

    def _get_or_create(self) -> EmpresaConfig:
        cfg = self.db.query(EmpresaConfig).filter(EmpresaConfig.id == 1).first()
        if not cfg:
            cfg = EmpresaConfig(
                id=1,
                sobre_nosotros=dict(SOBRE_NOSOTROS_DEFAULT),
                footer={},
            )
            self.db.add(cfg)
            self.db.commit()
            self.db.refresh(cfg)
        return cfg

    def obtener_empresa(self) -> EmpresaOut:
        cfg = self._get_or_create()
        sobre = {**SOBRE_NOSOTROS_DEFAULT, **(cfg.sobre_nosotros or {})}
        return EmpresaOut(sobreNosotros=sobre, footer=cfg.footer or {})

    def actualizar_empresa(self, payload: EmpresaUpdate) -> EmpresaOut:
        cfg = self._get_or_create()
        if payload.sobreNosotros is not None:
            actual = dict(SOBRE_NOSOTROS_DEFAULT)
            actual.update(cfg.sobre_nosotros or {})
            actual.update(payload.sobreNosotros.model_dump())
            cfg.sobre_nosotros = actual
        if payload.footer is not None:
            actual_footer = dict(cfg.footer or {})
            actual_footer.update(payload.footer)
            cfg.footer = actual_footer

        self.db.commit()
        self.db.refresh(cfg)
        return self.obtener_empresa()