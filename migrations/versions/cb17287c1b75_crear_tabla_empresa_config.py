"""crear tabla empresa_config

Revision ID: cb17287c1b75
Revises: 5a3ca0ac608e
Create Date: 2026-12-07 20:45:45.691093

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'cb17287c1b75'
down_revision: Union[str, Sequence[str], None] = '5a3ca0ac608e'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'empresa_config',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('sobre_nosotros', sa.JSON(), nullable=True),
        sa.Column('footer', sa.JSON(), nullable=True),
        sa.Column(
            'actualizado_en',
            sa.DateTime(),
            server_default=sa.text('now()'),
            nullable=True,
        ),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_table('empresa_config')