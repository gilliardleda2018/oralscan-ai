"""Persist prediction component availability.

Revision ID: 20260731_0002
Revises: 20260730_0001
Create Date: 2026-07-31
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260731_0002"
down_revision: str | None = "20260730_0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "predictions",
        sa.Column(
            "components_available",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'[]'"),
        ),
    )
    op.add_column(
        "predictions",
        sa.Column(
            "components_unavailable",
            sa.JSON(),
            nullable=False,
            server_default=sa.text("'{}'"),
        ),
    )
    op.add_column(
        "predictions",
        sa.Column(
            "decision_basis",
            sa.String(length=32),
            nullable=False,
            server_default="legacy",
        ),
    )


def downgrade() -> None:
    op.drop_column("predictions", "decision_basis")
    op.drop_column("predictions", "components_unavailable")
    op.drop_column("predictions", "components_available")
