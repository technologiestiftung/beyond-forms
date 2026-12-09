"""use money_nonneg and iso_country types consistently

Revision ID: 7d8644205a86
Revises: 2912d4ff396a
Create Date: 2026-12-08 12:22:32.403758

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '7d8644205a86'
down_revision: Union[str, Sequence[str], None] = '2912d4ff396a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.alter_column('users', 'rent_total',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True)
    op.alter_column('users', 'hot_water_costs',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True)
    op.alter_column('users', 'heating_costs',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True)
    op.alter_column('users', 'cable_tv_costs',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True)
    op.execute("UPDATE users SET nationality = NULLIF(UPPER(TRIM(nationality)), ''), "
               "second_nationality = NULLIF(UPPER(TRIM(second_nationality)), '')")
    op.alter_column('users', 'nationality',
               existing_type=sa.VARCHAR(length=255),
               type_=postgresql.DOMAIN('iso_country', sa.CHAR(length=2), constraint_name='iso_country_check', check="VALUE ~ '^[A-Z]{2}$'", create_type=False),
               existing_nullable=True)
    op.alter_column('users', 'second_nationality',
               existing_type=sa.VARCHAR(length=255),
               type_=postgresql.DOMAIN('iso_country', sa.CHAR(length=2), constraint_name='iso_country_check', check="VALUE ~ '^[A-Z]{2}$'", create_type=False),
               existing_nullable=True)
    op.alter_column('users', 'monthly_income',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True)
    op.alter_column('users', 'one_time_payments_expected_amount',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True,
               existing_server_default=sa.text('NULL::numeric'))
    op.alter_column('users', 'sublet_rent_income',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True,
               existing_server_default=sa.text('NULL::numeric'))
    op.alter_column('users', 'professional_expenses',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True)
    op.alter_column('users', 'garage_costs',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True)
    op.alter_column('users', 'household_energy_costs',
               existing_type=sa.NUMERIC(precision=10, scale=2),
               type_=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               existing_nullable=True)


def downgrade() -> None:
    """Downgrade schema."""
    op.alter_column('users', 'household_energy_costs',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True)
    op.alter_column('users', 'garage_costs',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True)
    op.alter_column('users', 'professional_expenses',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True)
    op.alter_column('users', 'sublet_rent_income',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True,
               existing_server_default=sa.text('NULL::numeric'))
    op.alter_column('users', 'one_time_payments_expected_amount',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True,
               existing_server_default=sa.text('NULL::numeric'))
    op.alter_column('users', 'monthly_income',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True)
    op.alter_column('users', 'second_nationality',
               existing_type=postgresql.DOMAIN('iso_country', sa.CHAR(length=2), constraint_name='iso_country_check', check="VALUE ~ '^[A-Z]{2}$'", create_type=False),
               type_=sa.VARCHAR(length=255),
               existing_nullable=True)
    op.alter_column('users', 'nationality',
               existing_type=postgresql.DOMAIN('iso_country', sa.CHAR(length=2), constraint_name='iso_country_check', check="VALUE ~ '^[A-Z]{2}$'", create_type=False),
               type_=sa.VARCHAR(length=255),
               existing_nullable=True)
    op.alter_column('users', 'cable_tv_costs',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True)
    op.alter_column('users', 'heating_costs',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True)
    op.alter_column('users', 'hot_water_costs',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True)
    op.alter_column('users', 'rent_total',
               existing_type=postgresql.DOMAIN('money_nonneg', sa.NUMERIC(precision=10, scale=2), constraint_name='money_nonneg_check', check='VALUE >= 0', create_type=False),
               type_=sa.NUMERIC(precision=10, scale=2),
               existing_nullable=True)
