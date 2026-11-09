"""
table_profile

Revision ID: 215ed2b4f692
Revises: d6234ab59789
Create Date: 2026-10-14 18:17:58.776924

"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op


revision: str = '215ed2b4f692'
down_revision: str | Sequence[str] | None = 'd6234ab59789'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('profiles',
    sa.Column('phone', sa.String(length=11), nullable=False),
    sa.Column('age', sa.Integer(), nullable=False),
    sa.Column('monthly_income', sa.Integer(), nullable=False),
    sa.Column('employment_type_id', sa.Integer(), nullable=False),
    sa.Column('has_property', sa.Boolean(), nullable=False),
    sa.ForeignKeyConstraint(
        ['employment_type_id'], ['employment_types.id'], ondelete='RESTRICT'
    ),
    sa.PrimaryKeyConstraint('phone')
    )
    op.create_index(
        op.f('ix_profiles_employment_type_id'),
        'profiles',
        ['employment_type_id'],
        unique=False
    )


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_profiles_employment_type_id'), table_name='profiles')
    op.drop_table('profiles')
