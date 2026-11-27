from datetime import datetime, timezone
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.infrastructure.database.session import get_db
from app.models.m1_auth_users.user import Persona, Rol, Usuario
from app.models.m1_auth_users.user_session import UserSession

bearer_scheme = HTTPBearer()

ROLE_MODULES: dict[str, list[str]] = {
    "SUPER_ADMIN": ["auth", "usuarios", "roles", "catalogo", "pedidos", "pagos", "devoluciones"],
    "ADMINISTRADOR": ["auth", "usuarios", "catalogo", "pedidos", "pagos", "devoluciones"],
    "VENDEDOR": ["auth", "catalogo", "pedidos", "pagos", "devoluciones"],
    "CLIENTE": ["auth", "clientes_me", "catalogo", "pedidos", "devoluciones"],
}


def get_current_session_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> tuple[Usuario, Persona, str, str]:
    token = credentials.credentials
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[getattr(settings, "JWT_ALGORITHM", "HS256")],
        )
    except jwt.PyJWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
        )

    jti = payload.get("jti")
    sub = payload.get("sub")
    if not jti or not sub:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Payload de token incompleto",
        )

    session_row = (
        db.query(UserSession)
        .filter(UserSession.jti == jti, UserSession.is_active.is_(True))
        .first()
    )
    now = datetime.now(timezone.utc)
    expires_at = session_row.expires_at if session_row else None
    if expires_at is not None and expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if not session_row or session_row.revoked_at is not None or (expires_at and expires_at <= now):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="La sesión está cerrada o ha expirado",
        )

    user = db.query(Usuario).filter(Usuario.id_usuario == int(sub)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuario no encontrado")

    persona = db.query(Persona).filter(Persona.id_persona == user.personas_id_persona).first()
    if not persona:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Persona no encontrada")

    rol = db.query(Rol).filter(Rol.id_rol == persona.rol_id_rol).first()
    role_name = (rol.nombre_rol if rol else "CLIENTE").upper()

    session_row.last_activity_at = now
    db.commit()

    return user, persona, role_name, jti


def require_roles(*allowed_roles: str):
    allowed = {r.upper() for r in allowed_roles}

    def _checker(current=Depends(get_current_session_user)):
        _, _, role_name, _ = current
        if role_name not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"El rol {role_name} no tiene permiso para esta acción",
            )
        return current

    return _checker