"""
table_loan

Revision ID: 88f78b7380dd
Revises: 215ed2b4f692
Create Date: 2026-10-14 18:18:49.013414

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '88f78b7380dd'
down_revision: str | Sequence[str] | None = '215ed2b4f692'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('loans',
    sa.Column('loan_id', sa.String(length=31), nullable=False),
    sa.Column('product_id', sa.Integer(), nullable=False),
    sa.Column('amount', sa.Integer(), nullable=False),
    sa.Column('issue_date', sa.TIMESTAMP(timezone=True), nullable=False),
    sa.Column('term_days', sa.Integer(), nullable=False),
    sa.Column('status_id', sa.Integer(), nullable=False),
    sa.Column('close_date', sa.TIMESTAMP(timezone=True), nullable=True),
    sa.Column('phone', sa.String(length=11), nullable=False),
    sa.ForeignKeyConstraint(['phone'], ['profiles.phone'], ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['product_id'], ['products.id'], ondelete='RESTRICT'),
    sa.ForeignKeyConstraint(['status_id'], ['loan_statuses.id'], ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('loan_id')
    )
    op.create_index(op.f('ix_loans_phone'), 'loans', ['phone'], unique=False)
    op.create_index(
        op.f('ix_loans_product_id'), 'loans', ['product_id'], unique=False
    )
    op.create_index(
        op.f('ix_loans_status_id'), 'loans', ['status_id'], unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_loans_status_id'), table_name='loans')
    op.drop_index(op.f('ix_loans_product_id'), table_name='loans')
    op.drop_index(op.f('ix_loans_phone'), table_name='loans')
    op.drop_table('loans')
