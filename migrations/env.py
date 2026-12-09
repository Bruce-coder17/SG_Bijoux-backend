"""Configuración de entorno para migraciones de Alembic en SG Bijoux."""

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from app.core.config import settings
from app.infrastructure.database.base import Base

# Importa aquí los modelos ORM de los módulos para que Alembic los detecte
from app.models.m1_auth_users.user import Persona, Rol, Usuario  # noqa: F401
from app.models.m1_auth_users.user_session import UserSession  # noqa: F401
from app.models.m2_catalogo.category import Category  # noqa: F401
from app.models.m2_catalogo.product import Product  # noqa: F401
from app.models.m3_inv_carrito.cart_order import (  # noqa: F401
    CartItem,
    Order,
    OrderItem,
    OrderShipping,
)
from app.models.m3_inv_carrito.cart_order import (  # noqa: F401
    CartItem,
    Order,
    OrderItem,
    OrderShipping,
)
from app.models.m4_operaciones.payment import Payment  # noqa: F401
from app.models.m5_postventa.postventa import Devolucion, Pqrs  # noqa: F401
from app.models.m5_postventa.postventa import Devolucion, Pqrs  # noqa: F401
from app.models.m5_postventa.empresa import EmpresaConfig  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

config.set_main_option(
    "sqlalchemy.url",
    settings.DATABASE_URL.replace("%", "%%"),
)

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    """Ejecuta migraciones en modo offline generando SQL."""
    context.configure(
        url=settings.DATABASE_URL,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Ejecuta migraciones conectándose directamente a MySQL."""
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()