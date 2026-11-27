"""Excepciones base del dominio y la aplicación para SG Bijoux."""


class AppError(Exception):
    """Error base controlado de la aplicación."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class NotFoundError(AppError):
    """Recurso no encontrado en base de datos (HTTP 404)."""

    def __init__(self, message: str = "Recurso no encontrado.") -> None:
        super().__init__(message=message, status_code=404)


class ConflictError(AppError):
    """Conflicto por duplicidad, estado inválido o restricción de negocio (HTTP 409)."""

    def __init__(self, message: str = "Conflicto con el estado actual del recurso.") -> None:
        super().__init__(message=message, status_code=409)


class ForbiddenError(AppError):
    """Usuario autenticado pero sin permisos suficientes para la acción (HTTP 403)."""

    def __init__(self, message: str = "No tienes permisos para realizar esta acción.") -> None:
        super().__init__(message=message, status_code=403)