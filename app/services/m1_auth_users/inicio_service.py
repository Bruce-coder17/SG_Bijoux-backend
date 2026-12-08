from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.repositories.m1_auth_users.inicio_repository import InicioRepository
from app.schemas.m1_auth_users.inicio import InicioUpdate

ALLOWED_IMAGE_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/gif": ".gif",
}
MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
UPLOAD_DIR = Path("uploads/inicio")


class InicioService:
    def __init__(self, db: Session):
        self.repo = InicioRepository(db)

    def obtener_inicio(self):
        return self.repo.get_or_create_config()

    def actualizar_inicio(self, payload: InicioUpdate):
        hero_titulo = payload.hero_titulo.strip()
        hero_subtitulo = payload.hero_subtitulo.strip()
        novedades_titulo = payload.novedades_titulo.strip()

        if not hero_titulo or not hero_subtitulo or not novedades_titulo:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="Los campos obligatorios del inicio no pueden estar vacíos.",
            )

        data = {
            "badge_texto": (payload.badge_texto or "Nueva Colección 2026").strip(),
            "hero_titulo": hero_titulo,
            "hero_subtitulo": hero_subtitulo,
            "hero_imagen_url": (payload.hero_imagen_url or "").strip() or None,
            "precio_desde": (payload.precio_desde or "$5000").strip(),
            "novedades_titulo": novedades_titulo,
            "novedades_descripcion": (payload.novedades_descripcion or "").strip(),
        }
        ids_unicos = list(dict.fromkeys(payload.productos_destacados_ids or []))

        try:
            config = self.repo.get_or_create_config()
            return self.repo.update_config(config, data, ids_unicos)
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            ) from exc

    async def subir_imagen_hero(self, file: UploadFile) -> str:
        ext = ALLOWED_IMAGE_TYPES.get(file.content_type or "")
        if not ext:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Formato de imagen no permitido. Usa JPG, PNG, WEBP o GIF.",
            )

        contenido = await file.read()
        if len(contenido) > MAX_IMAGE_BYTES:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="La imagen supera el límite de 5 MB.",
            )

        UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
        nombre_archivo = f"{uuid4().hex}{ext}"
        ruta_destino = UPLOAD_DIR / nombre_archivo
        ruta_destino.write_bytes(contenido)

        return f"/uploads/inicio/{nombre_archivo}"