"""Document provenance metadata_json nullable column on books (INT-022).

Revision ID: 20261205_0005
Revises: 20261128_0004
Create Date: 2026-12-05 18:25:00
"""
from __future__ import annotations

from alembic import op
import sqlalchemy as sa

revision: str = "20261205_0005"
down_revision: str | None = "20261128_0004"
branch_labels: str | tuple[str, ...] | None = None
depends_on: str | tuple[str, ...] | None = None


def _has_column(table: str, col: str) -> bool:
    insp = sa.inspect(op.get_bind())
    if table not in insp.get_table_names():
        return True
    return col in {c["name"] for c in insp.get_columns(table)}


def upgrade() -> None:
    if not _has_column("books", "metadata_json"):
        op.add_column("books", sa.Column("metadata_json", sa.Text(), nullable=True))


def downgrade() -> None:
    if _has_column("books", "metadata_json"):
        op.drop_column("books", "metadata_json")
