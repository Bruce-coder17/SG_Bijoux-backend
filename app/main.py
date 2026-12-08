"""Punto de entrada principal de la API REST de SG Bijoux."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.health import router as health_router
from app.api.v1.router import api_router
from app.core.config import settings


def create_application() -> FastAPI:
    """Construye y configura la instancia de FastAPI."""
    application = FastAPI(
        title=settings.APP_NAME,
        version="1.0.0",
        debug=settings.DEBUG,
        description="API REST del sistema e-commerce SG Bijoux (bisutería artesanal).",
    )

    # Habilita CORS para conectar con el frontend en React
    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Carpeta estática para imágenes subidas (ej. hero de inicio)
    uploads_dir = Path("uploads")
    uploads_dir.mkdir(parents=True, exist_ok=True)
    application.mount("/uploads", StaticFiles(directory=str(uploads_dir)), name="uploads")

    # Se incluye api_router sin prefix adicional porque cada endpoint ya inicia con /api/v1
    application.include_router(health_router)
    application.include_router(api_router)

    return application


app = create_application()