"""table_product

Revision ID: d6234ab59789
Revises: d034f39af19a
Create Date: 2026-10-14 18:16:51.453407

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = 'd6234ab59789'
down_revision: str | Sequence[str] | None = 'd034f39af19a'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('products',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=30), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(
        op.f('ix_products_name'), 'products', ['name'], unique=True
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_products_name'), table_name='products')
    op.drop_table('products')
