from enum import Enum
from uuid import UUID

from pydantic import BaseModel, Field


class TriageCategory(str, Enum):
    baixa_suspeicao = "baixa_suspeicao"
    avaliacao_prioritaria = "avaliacao_prioritaria"
    inconclusivo = "inconclusivo"


class ImageQualityMetrics(BaseModel):
    laplacian_variance: float = Field(ge=0)
    mean_brightness: float = Field(ge=0, le=255)
    saturated_pixel_ratio: float = Field(ge=0, le=1)


class ImageQualityResult(BaseModel):
    is_acceptable: bool
    width: int | None = None
    height: int | None = None
    mime_type: str | None = None
    metrics: ImageQualityMetrics | None = None
    reasons: list[str] = Field(default_factory=list)
    recapture_instruction: str | None = None


class ComponentScores(BaseModel):
    clinical: float | None = Field(default=None, ge=0, le=1)
    visual: float | None = Field(default=None, ge=0, le=1)
    combined: float | None = Field(default=None, ge=0, le=1)


class TriageResponse(BaseModel):
    case_id: UUID | None = None
    prediction_id: UUID | None = None
    category: TriageCategory
    scores: ComponentScores
    image_quality: ImageQualityResult
    contributing_factors: list[str]
    model_versions: dict[str, str]
    components_available: list[str]
    components_unavailable: dict[str, str]
    decision_basis: str
    limitations: list[str]
    recommended_action: str
