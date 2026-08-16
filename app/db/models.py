from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
    Uuid,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


json_type = JSON()


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Case(Base):
    __tablename__ = "cases"
    __table_args__ = (
        CheckConstraint(
            "status IN ('received', 'completed', 'inconclusive')",
            name="valid_status",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    pseudonymous_patient_id: Mapped[UUID] = mapped_column(Uuid, index=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), default="received", nullable=False)
    consent_version: Mapped[str] = mapped_column(String(64), nullable=False)

    clinical_assessments: Mapped[list[ClinicalAssessment]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    images: Mapped[list[ImageRecord]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    predictions: Mapped[list[Prediction]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )
    labels: Mapped[list[Label]] = relationship(
        back_populates="case", cascade="all, delete-orphan"
    )


class ClinicalAssessment(Base):
    __tablename__ = "clinical_assessments"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    age: Mapped[int] = mapped_column(Integer, nullable=False)
    sex: Mapped[str] = mapped_column(String(32), nullable=False)
    immunosuppression: Mapped[bool] = mapped_column(nullable=False)
    previous_head_neck_cancer: Mapped[bool] = mapped_column(nullable=False)
    lesion_location: Mapped[str] = mapped_column(String(64), nullable=False)
    duration_days: Mapped[int | None] = mapped_column(Integer)
    pain: Mapped[bool] = mapped_column(nullable=False)
    bleeding: Mapped[bool] = mapped_column(nullable=False)
    induration: Mapped[bool] = mapped_column(nullable=False)
    growth: Mapped[bool] = mapped_column(nullable=False)
    speech_change: Mapped[bool] = mapped_column(nullable=False)
    swallowing_difficulty: Mapped[bool] = mapped_column(nullable=False)
    neck_nodule: Mapped[bool] = mapped_column(nullable=False)
    smoking_status: Mapped[str] = mapped_column(String(32), nullable=False)
    pack_years: Mapped[float | None] = mapped_column(Float)
    alcohol_use: Mapped[str] = mapped_column(String(32), nullable=False)
    occupational_sun_exposure: Mapped[bool] = mapped_column(nullable=False)
    original_payload: Mapped[dict[str, Any]] = mapped_column(json_type, nullable=False)

    case: Mapped[Case] = relationship(back_populates="clinical_assessments")


class ImageRecord(Base):
    __tablename__ = "images"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    private_uri: Mapped[str] = mapped_column(Text, nullable=False)
    sha256: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    mime_type: Mapped[str | None] = mapped_column(String(128))
    width: Mapped[int | None] = mapped_column(Integer)
    height: Mapped[int | None] = mapped_column(Integer)
    quality_acceptable: Mapped[bool] = mapped_column(nullable=False)
    quality_details: Mapped[dict[str, Any]] = mapped_column(json_type, nullable=False)

    case: Mapped[Case] = relationship(back_populates="images")


class Prediction(Base):
    __tablename__ = "predictions"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    clinical_score: Mapped[float | None] = mapped_column(Float)
    visual_score: Mapped[float | None] = mapped_column(Float)
    combined_score: Mapped[float | None] = mapped_column(Float)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    component_versions: Mapped[dict[str, str]] = mapped_column(json_type, nullable=False)
    contributing_factors: Mapped[list[str]] = mapped_column(json_type, nullable=False)
    limitations: Mapped[list[str]] = mapped_column(json_type, nullable=False)
    components_available: Mapped[list[str]] = mapped_column(
        json_type, default=list, nullable=False
    )
    components_unavailable: Mapped[dict[str, str]] = mapped_column(
        json_type, default=dict, nullable=False
    )
    decision_basis: Mapped[str] = mapped_column(String(32), nullable=False)

    case: Mapped[Case] = relationship(back_populates="predictions")


class Label(Base):
    __tablename__ = "labels"
    __table_args__ = (
        CheckConstraint(
            "label_source IN ('anatomopatologico', 'consenso_especialistas', "
            "'seguimento_clinico', 'hipotese')",
            name="valid_source",
        ),
        CheckConstraint("certainty_grade IN ('A', 'B', 'C', 'D')", name="valid_certainty"),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    case_id: Mapped[UUID] = mapped_column(
        ForeignKey("cases.id", ondelete="CASCADE"), index=True, nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, nullable=False
    )
    pathology_result: Mapped[str | None] = mapped_column(Text)
    label_source: Mapped[str] = mapped_column(String(32), nullable=False)
    certainty_grade: Mapped[str] = mapped_column(String(1), nullable=False)

    case: Mapped[Case] = relationship(back_populates="labels")
