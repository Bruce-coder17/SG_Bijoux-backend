"""crear tabla inicio_config y destacados

Revision ID: 5a3ca0ac608e
Revises: 4872c4a933b6
Create Date: 2026-12-07 18:26:14.050593

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5a3ca0ac608e'
down_revision: Union[str, Sequence[str], None] = '4872c4a933b6'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'inicio_config',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('badge_texto', sa.String(length=120), nullable=False),
        sa.Column('hero_titulo', sa.String(length=200), nullable=False),
        sa.Column('hero_subtitulo', sa.Text(), nullable=False),
        sa.Column('hero_imagen_url', sa.String(length=500), nullable=True),
        sa.Column('precio_desde', sa.String(length=60), nullable=False),
        sa.Column('novedades_titulo', sa.String(length=200), nullable=False),
        sa.Column('novedades_descripcion', sa.Text(), nullable=False),
        sa.Column(
            'updated_at',
            sa.DateTime(timezone=True),
            server_default=sa.text('now()'),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint('id'),
    )
    op.create_index(op.f('ix_inicio_config_id'), 'inicio_config', ['id'], unique=False)
    op.create_table(
        'inicio_productos_destacados',
        sa.Column('inicio_id', sa.Integer(), nullable=False),
        sa.Column('producto_id', sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(['inicio_id'], ['inicio_config.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['producto_id'], ['products.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('inicio_id', 'producto_id'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('inicio_productos_destacados')
    op.drop_index(op.f('ix_inicio_config_id'), table_name='inicio_config')
    op.drop_table('inicio_config')