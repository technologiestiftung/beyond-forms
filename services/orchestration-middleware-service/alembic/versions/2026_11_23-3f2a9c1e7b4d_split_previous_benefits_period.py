"""split previous_benefits_period into start and end dates

Revision ID: 3f2a9c1e7b4d
Revises: d5edb8deb66f
Create Date: 2026-11-23 12:00:00.000000

"""
import datetime
import re
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '3f2a9c1e7b4d'
down_revision: Union[str, Sequence[str], None] = 'd5edb8deb66f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLES = ("users", "associated_persons")
_DATE_RE = re.compile(r"(\d{1,2})\.(\d{1,2})\.(\d{4})|(\d{4})-(\d{2})-(\d{2})")


def _dates(period: str) -> list[datetime.date]:
    dates = []
    for de_day, de_month, de_year, iso_year, iso_month, iso_day in _DATE_RE.findall(period):
        try:
            if de_year:
                dates.append(datetime.date(int(de_year), int(de_month), int(de_day)))
            else:
                dates.append(datetime.date(int(iso_year), int(iso_month), int(iso_day)))
        except ValueError:
            continue
    return dates


def upgrade() -> None:
    """Upgrade schema."""
    bind = op.get_bind()
    for table in TABLES:
        op.add_column(table, sa.Column('previous_benefits_start_date', sa.Date(), nullable=True))
        op.add_column(table, sa.Column('previous_benefits_end_date', sa.Date(), nullable=True))
        rows = bind.execute(
            sa.text(f"SELECT id, previous_benefits_period FROM {table} WHERE previous_benefits_period IS NOT NULL")
        )
        for row_id, period in rows.fetchall():
            # a single date records an ongoing or ended claim by its end, as the demo personas do
            dates = _dates(period)
            if not dates:
                continue
            bind.execute(
                sa.text(f"UPDATE {table} SET previous_benefits_start_date = :start, previous_benefits_end_date = :end WHERE id = :id"),
                {"start": dates[0] if len(dates) > 1 else None, "end": dates[-1], "id": row_id},
            )
        op.drop_column(table, 'previous_benefits_period')
        op.create_check_constraint(
            f'{table}_previous_benefits_period',
            table,
            'previous_benefits_start_date IS NULL OR previous_benefits_end_date IS NULL '
            'OR previous_benefits_end_date >= previous_benefits_start_date',
        )


def downgrade() -> None:
    """Downgrade schema."""
    for table in TABLES:
        op.drop_constraint(f'{table}_previous_benefits_period', table, type_='check')
        op.add_column(table, sa.Column('previous_benefits_period', sa.VARCHAR(length=255), nullable=True))
        op.execute(
            f"UPDATE {table} SET previous_benefits_period = concat_ws(' - ', "
            "to_char(previous_benefits_start_date, 'DD.MM.YYYY'), to_char(previous_benefits_end_date, 'DD.MM.YYYY')) "
            "WHERE previous_benefits_start_date IS NOT NULL OR previous_benefits_end_date IS NOT NULL"
        )
        op.drop_column(table, 'previous_benefits_end_date')
        op.drop_column(table, 'previous_benefits_start_date')
