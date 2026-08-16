from datetime import datetime
from uuid import UUID

from pydantic import BaseModel

from app.schemas.triage import ComponentScores, ImageQualityResult, TriageCategory


class PredictionAudit(BaseModel):
    id: UUID
    created_at: datetime
    category: TriageCategory
    scores: ComponentScores
    component_versions: dict[str, str]
    contributing_factors: list[str]
    components_available: list[str]
    components_unavailable: dict[str, str]
    decision_basis: str


class ImageAudit(BaseModel):
    id: UUID
    created_at: datetime
    private_uri: str
    sha256: str
    quality: ImageQualityResult


class CaseAuditResponse(BaseModel):
    id: UUID
    pseudonymous_patient_id: UUID
    created_at: datetime
    status: str
    consent_version: str
    clinical_assessment_count: int
    images: list[ImageAudit]
    predictions: list[PredictionAudit]
    label_count: int


class PriorityQueueItem(BaseModel):
    case_id: UUID
    created_at: datetime
    status: str
    category: TriageCategory
    priority_rank: int
    score: float | None
    contributing_factors: list[str]
    image_quality_acceptable: bool


class PriorityQueueResponse(BaseModel):
    items: list[PriorityQueueItem]
    total: int
    offset: int
    limit: int
