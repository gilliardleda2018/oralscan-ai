"""Initial persistence and audit schema.

Revision ID: 20260730_0001
Revises:
Create Date: 2026-07-30
"""
from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa


revision: str = "20260730_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "cases",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("pseudonymous_patient_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False),
        sa.Column("consent_version", sa.String(length=64), nullable=False),
        sa.CheckConstraint(
            "status IN ('received', 'completed', 'inconclusive')",
            name="ck_cases_valid_status",
        ),
        sa.PrimaryKeyConstraint("id", name="pk_cases"),
    )
    op.create_index(
        "ix_cases_pseudonymous_patient_id", "cases", ["pseudonymous_patient_id"]
    )

    op.create_table(
        "clinical_assessments",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("age", sa.Integer(), nullable=False),
        sa.Column("sex", sa.String(length=32), nullable=False),
        sa.Column("immunosuppression", sa.Boolean(), nullable=False),
        sa.Column("previous_head_neck_cancer", sa.Boolean(), nullable=False),
        sa.Column("lesion_location", sa.String(length=64), nullable=False),
        sa.Column("duration_days", sa.Integer(), nullable=True),
        sa.Column("pain", sa.Boolean(), nullable=False),
        sa.Column("bleeding", sa.Boolean(), nullable=False),
        sa.Column("induration", sa.Boolean(), nullable=False),
        sa.Column("growth", sa.Boolean(), nullable=False),
        sa.Column("speech_change", sa.Boolean(), nullable=False),
        sa.Column("swallowing_difficulty", sa.Boolean(), nullable=False),
        sa.Column("neck_nodule", sa.Boolean(), nullable=False),
        sa.Column("smoking_status", sa.String(length=32), nullable=False),
        sa.Column("pack_years", sa.Float(), nullable=True),
        sa.Column("alcohol_use", sa.String(length=32), nullable=False),
        sa.Column("occupational_sun_exposure", sa.Boolean(), nullable=False),
        sa.Column("original_payload", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["case_id"], ["cases.id"], name="fk_clinical_assessments_case_id_cases", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_clinical_assessments"),
    )
    op.create_index("ix_clinical_assessments_case_id", "clinical_assessments", ["case_id"])

    op.create_table(
        "images",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("private_uri", sa.Text(), nullable=False),
        sa.Column("sha256", sa.String(length=64), nullable=False),
        sa.Column("mime_type", sa.String(length=128), nullable=True),
        sa.Column("width", sa.Integer(), nullable=True),
        sa.Column("height", sa.Integer(), nullable=True),
        sa.Column("quality_acceptable", sa.Boolean(), nullable=False),
        sa.Column("quality_details", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["case_id"], ["cases.id"], name="fk_images_case_id_cases", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_images"),
    )
    op.create_index("ix_images_case_id", "images", ["case_id"])
    op.create_index("ix_images_sha256", "images", ["sha256"])

    op.create_table(
        "predictions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("clinical_score", sa.Float(), nullable=True),
        sa.Column("visual_score", sa.Float(), nullable=True),
        sa.Column("combined_score", sa.Float(), nullable=True),
        sa.Column("category", sa.String(length=64), nullable=False),
        sa.Column("component_versions", sa.JSON(), nullable=False),
        sa.Column("contributing_factors", sa.JSON(), nullable=False),
        sa.Column("limitations", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["case_id"], ["cases.id"], name="fk_predictions_case_id_cases", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_predictions"),
    )
    op.create_index("ix_predictions_case_id", "predictions", ["case_id"])

    op.create_table(
        "labels",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("case_id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("pathology_result", sa.Text(), nullable=True),
        sa.Column("label_source", sa.String(length=32), nullable=False),
        sa.Column("certainty_grade", sa.String(length=1), nullable=False),
        sa.CheckConstraint(
            "label_source IN ('anatomopatologico', 'consenso_especialistas', "
            "'seguimento_clinico', 'hipotese')",
            name="ck_labels_valid_source",
        ),
        sa.CheckConstraint(
            "certainty_grade IN ('A', 'B', 'C', 'D')",
            name="ck_labels_valid_certainty",
        ),
        sa.ForeignKeyConstraint(
            ["case_id"], ["cases.id"], name="fk_labels_case_id_cases", ondelete="CASCADE"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_labels"),
    )
    op.create_index("ix_labels_case_id", "labels", ["case_id"])


def downgrade() -> None:
    op.drop_index("ix_labels_case_id", table_name="labels")
    op.drop_table("labels")
    op.drop_index("ix_predictions_case_id", table_name="predictions")
    op.drop_table("predictions")
    op.drop_index("ix_images_sha256", table_name="images")
    op.drop_index("ix_images_case_id", table_name="images")
    op.drop_table("images")
    op.drop_index("ix_clinical_assessments_case_id", table_name="clinical_assessments")
    op.drop_table("clinical_assessments")
    op.drop_index("ix_cases_pseudonymous_patient_id", table_name="cases")
    op.drop_table("cases")
