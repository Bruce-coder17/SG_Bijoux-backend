"""Configuración centralizada de SG Bijoux mediante variables de entorno."""

from functools import lru_cache
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Define y valida las variables de entorno requeridas por la aplicación."""

    # Metadatos y prefijo de versión de la API
    APP_NAME: str = "SG Bijoux API"
    APP_ENV: str = "development"
    DEBUG: bool = False
    API_V1_PREFIX: str = "/api/v1"

    # Conexión a base de datos MySQL
    DATABASE_URL: str

    # Parámetros de seguridad JWT y expiración/inactividad de sesión
    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    SESSION_INACTIVITY_MINUTES: int = 30

    # URLs del frontend React autorizadas para peticiones cross-origin (CORS)
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Configuración SMTP para envío de códigos de recuperación (E-003 / SYS-FR-003)
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USERNAME: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    SMTP_FROM_NAME: str = "SG Bijoux"
    SMTP_USE_TLS: bool = True

    # Datos opcionales para script inicial de Super Admin
    SUPER_ADMIN_FULL_NAME: str | None = None
    SUPER_ADMIN_EMAIL: str | None = None
    SUPER_ADMIN_PASSWORD: str | None = None
    SUPER_ADMIN_PHONE: str | None = None
    SUPER_ADMIN_ADDRESS: str | None = None

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> list[str]:
        """Convierte CORS_ORIGINS (texto separado por comas) en una lista limpia."""
        return [
            origin.strip()
            for origin in self.CORS_ORIGINS.split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    """Retorna una única instancia cacheada de Settings para toda la app."""
    return Settings()


# Instancia global importable desde otros módulos
settings = get_settings()