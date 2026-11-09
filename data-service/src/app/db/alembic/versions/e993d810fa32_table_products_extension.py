"""
table_products_extension

Revision ID: e993d810fa32
Revises: 88f78b7380dd
Create Date: 2026-10-17 16:47:43.563199

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = 'e993d810fa32'
down_revision: str | Sequence[str] | None = '88f78b7380dd'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('products', sa.Column('max_amount', sa.Integer(), nullable=False))
    op.add_column('products', sa.Column('term_days', sa.Integer(), nullable=False))
    op.add_column('products', sa.Column('interest_rate_daily', sa.Numeric(precision=5, scale=2), nullable=False))
    op.add_column('products', sa.Column('flow_type', sa.String(length=10), nullable=False))
    op.create_index(op.f('ix_products_flow_type'), 'products', ['flow_type'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_products_flow_type'), table_name='products')
    op.drop_column('products', 'flow_type')
    op.drop_column('products', 'interest_rate_daily')
    op.drop_column('products', 'term_days')
    op.drop_column('products', 'max_amount')
