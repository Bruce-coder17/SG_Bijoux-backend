"""Router principal de la versión 1 (/api/v1) que agrupa los 5 módulos de SG Bijoux."""

from fastapi import APIRouter

from app.api.v1.m1_auth_users import router as m1_router
from app.api.v1.m2_catalogo import router as m2_router
from app.api.v1.m3_inv_carrito import router as m3_router
from app.api.v1.m4_operaciones import router as m4_router
from app.api.v1.m5_postventa import router as m5_router
from app.api.v1.m6_usuarios.users import router as m6_users_router

api_router = APIRouter()

# Registro modular para evitar conflictos en Git Flow
api_router.include_router(m1_router)
api_router.include_router(m2_router)
api_router.include_router(m3_router)
api_router.include_router(m4_router)
api_router.include_router(m5_router)
api_router.include_router(m6_users_router)