"""drop income columns in favour of income entries

Revision ID: 374bb87916a0
Revises: 7d8644205a86
Create Date: 2026-12-08 14:36:15.124315

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '374bb87916a0'
down_revision: Union[str, Sequence[str], None] = '7d8644205a86'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.drop_column('associated_persons', 'monthly_pension_income')
    op.drop_column('associated_persons', 'monthly_income')
    op.drop_column('users', 'monthly_income')


def downgrade() -> None:
    """Downgrade schema."""
    op.add_column('users', sa.Column('monthly_income', postgresql.DOMAIN('money_nonneg', sa.NUMERIC(), constraint_name='money_nonneg_check', check='VALUE >= 0::numeric', create_type=False), autoincrement=False, nullable=True))
    op.add_column('associated_persons', sa.Column('monthly_income', postgresql.DOMAIN('money_nonneg', sa.NUMERIC(), constraint_name='money_nonneg_check', check='VALUE >= 0::numeric', create_type=False), autoincrement=False, nullable=True))
    op.add_column('associated_persons', sa.Column('monthly_pension_income', postgresql.DOMAIN('money_nonneg', sa.NUMERIC(), constraint_name='money_nonneg_check', check='VALUE >= 0::numeric', create_type=False), autoincrement=False, nullable=True))
