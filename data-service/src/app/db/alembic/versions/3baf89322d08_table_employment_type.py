"""
table_employment_type

Revision ID: 3baf89322d08
Revises: 
Create Date: 2026-10-14 18:15:24.008936

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '3baf89322d08'
down_revision: str | Sequence[str] | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('employment_types',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=20), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(
        op.f('ix_employment_types_name'),
        'employment_types',
        ['name'],
        unique=True
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_employment_types_name'), table_name='employment_types')
    op.drop_table('employment_types')
