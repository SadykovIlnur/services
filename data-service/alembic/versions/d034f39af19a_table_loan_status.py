"""
table_loan_status

Revision ID: d034f39af19a
Revises: 3baf89322d08
Create Date: 2026-10-14 18:16:15.263470

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = 'd034f39af19a'
down_revision: str | Sequence[str] | None = '3baf89322d08'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('loan_statuses',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('name', sa.String(length=10), nullable=False),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(
        op.f('ix_loan_statuses_name'), 'loan_statuses', ['name'], unique=True
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_loan_statuses_name'), table_name='loan_statuses')
    op.drop_table('loan_statuses')
