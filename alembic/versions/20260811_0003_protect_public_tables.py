"""Protect public tables from direct Data API access.

Revision ID: 20260811_0003
Revises: 20260731_0002
Create Date: 2026-08-11
"""
from collections.abc import Sequence

from alembic import op


revision: str = "20260811_0003"
down_revision: str | None = "20260731_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


_TABLES = (
    "cases",
    "clinical_assessments",
    "images",
    "predictions",
    "labels",
    "alembic_version",
)


def upgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return

    for table in _TABLES:
        op.execute(f'ALTER TABLE public."{table}" ENABLE ROW LEVEL SECURITY')
        op.execute(f'REVOKE ALL ON TABLE public."{table}" FROM anon, authenticated')


def downgrade() -> None:
    if op.get_bind().dialect.name != "postgresql":
        return

    for table in reversed(_TABLES):
        op.execute(f'ALTER TABLE public."{table}" DISABLE ROW LEVEL SECURITY')
