from __future__ import annotations

from dataclasses import dataclass
import json
import math
from pathlib import Path
from typing import Protocol, runtime_checkable


@dataclass(frozen=True)
class FusionPrediction:
    probability: float | None
    available: bool
    version: str
    reason: str | None = None


@runtime_checkable
class FusionModel(Protocol):
    version: str
    threshold: float
    component_versions: dict[str, str]

    def predict(
        self, clinical_score: float | None, visual_score: float | None
    ) -> FusionPrediction: ...


class UnavailableFusionModel:
    version = "fusion-not-configured"
    threshold = 0.5
    component_versions: dict[str, str] = {}

    def predict(
        self, clinical_score: float | None, visual_score: float | None
    ) -> FusionPrediction:
        return FusionPrediction(
            probability=None,
            available=False,
            version=self.version,
            reason="fusion_model_not_configured",
        )


class LogisticLateFusionModel:
    def __init__(
        self,
        *,
        clinical_coefficient: float,
        visual_coefficient: float,
        intercept: float,
        version: str,
        threshold: float = 0.5,
        clinical_model_version: str | None = None,
        visual_model_version: str | None = None,
    ) -> None:
        if not version.strip():
            raise ValueError("A non-empty fusion model version is required")
        values = (clinical_coefficient, visual_coefficient, intercept)
        if any(not math.isfinite(value) for value in values):
            raise ValueError("Fusion coefficients and intercept must be finite")
        if not 0 < threshold < 1:
            raise ValueError("Fusion threshold must be between 0 and 1")
        self.clinical_coefficient = clinical_coefficient
        self.visual_coefficient = visual_coefficient
        self.intercept = intercept
        self.version = version
        self.threshold = threshold
        self.component_versions = {}
        if clinical_model_version:
            self.component_versions["clinical"] = clinical_model_version
        if visual_model_version:
            self.component_versions["visual"] = visual_model_version

    @classmethod
    def from_artifact(cls, path: str | Path) -> "LogisticLateFusionModel":
        artifact = json.loads(Path(path).read_text(encoding="utf-8"))
        if artifact.get("component_order") != ["clinical_score", "visual_score"]:
            raise ValueError("Fusion artifact component order is incompatible")
        return cls(
            clinical_coefficient=float(artifact["coefficients"][0]),
            visual_coefficient=float(artifact["coefficients"][1]),
            intercept=float(artifact["intercept"]),
            version=str(artifact["version"]),
            threshold=float(artifact["threshold"]),
            clinical_model_version=str(artifact["component_versions"]["clinical"]),
            visual_model_version=str(artifact["component_versions"]["visual"]),
        )

    def predict(
        self, clinical_score: float | None, visual_score: float | None
    ) -> FusionPrediction:
        if clinical_score is None or visual_score is None:
            return FusionPrediction(
                probability=None,
                available=False,
                version=self.version,
                reason="requires_clinical_and_visual_scores",
            )
        if not 0 <= clinical_score <= 1 or not 0 <= visual_score <= 1:
            raise ValueError("Component scores must be between 0 and 1")
        logit = (
            self.intercept
            + self.clinical_coefficient * clinical_score
            + self.visual_coefficient * visual_score
        )
        if logit >= 0:
            probability = 1 / (1 + math.exp(-logit))
        else:
            exponential = math.exp(logit)
            probability = exponential / (1 + exponential)
        return FusionPrediction(
            probability=probability,
            available=True,
            version=self.version,
        )
