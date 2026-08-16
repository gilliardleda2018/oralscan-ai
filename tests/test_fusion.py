import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from app.ml.fusion_training import (
    FusionTrainingConfig,
    train_late_fusion,
    validate_fusion_frame,
)
from app.models.fusion import LogisticLateFusionModel
from app.models.pytorch_vision import VisionOutputError
from app.models.vision_contracts import (
    ClassificationResult,
    VisionPrediction,
)
from app.schemas.clinical import TriagePayload
from app.schemas.triage import ImageQualityResult, TriageCategory
from app.services.triage_service import TriageService
from tests.test_triage import valid_payload


def synthetic_fusion_frame(patient_count: int = 100) -> pd.DataFrame:
    rows = []
    for patient_index in range(patient_count):
        target = patient_index % 2
        for observation in range(2):
            clinical = (0.68 if target else 0.32) + (observation * 0.01)
            visual = (0.78 if target else 0.22) - (observation * 0.01)
            rows.append(
                {
                    "pseudonymous_patient_id": f"patient-{patient_index:03d}",
                    "target": target,
                    "clinical_score": clinical,
                    "visual_score": visual,
                    "score_provenance": "out_of_fold",
                }
            )
    return pd.DataFrame(rows)


def test_trains_comparable_versioned_fusion_artifact(tmp_path: Path) -> None:
    frame = synthetic_fusion_frame()
    config = FusionTrainingConfig(
        version="fusion-test-v1",
        clinical_model_version="clinical-v1",
        visual_model_version="visual-v1",
        source_data_sha256="a" * 64,
    )
    result = train_late_fusion(frame, tmp_path, config)

    assert result.split_patient_ids["train"].isdisjoint(
        result.split_patient_ids["test"]
    )
    assert set(result.metrics) == {"clinical_only", "visual_only", "late_fusion"}
    assert len({metrics["n"] for metrics in result.metrics.values()}) == 1
    artifact_path = result.artifact_dir / "fusion.json"
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    assert artifact["component_order"] == ["clinical_score", "visual_score"]
    assert artifact["component_versions"] == {
        "clinical": "clinical-v1",
        "visual": "visual-v1",
    }
    assert "pseudonymous_patient_id" not in json.dumps(artifact)

    model = LogisticLateFusionModel.from_artifact(artifact_path)
    prediction = model.predict(0.8, 0.9)
    assert prediction.available is True
    assert prediction.probability is not None
    assert 0 <= prediction.probability <= 1
    assert model.threshold == 0.5

    with pytest.raises(FileExistsError, match="already exists"):
        train_late_fusion(frame, tmp_path, config)


def test_fusion_training_rejects_missing_scores_and_leakage() -> None:
    missing = synthetic_fusion_frame()
    missing.loc[0, "visual_score"] = np.nan
    with pytest.raises(ValueError, match="every row"):
        validate_fusion_frame(missing)

    leakage = synthetic_fusion_frame()
    leakage["diagnosis"] = "forbidden"
    with pytest.raises(ValueError, match="Forbidden"):
        validate_fusion_frame(leakage)

    in_sample = synthetic_fusion_frame()
    in_sample.loc[0, "score_provenance"] = "in_sample"
    with pytest.raises(ValueError, match="out_of_fold"):
        validate_fusion_frame(in_sample)


class AvailableVisionModel:
    version = "visual-test-v1"

    def __init__(self, probability: float = 0.8) -> None:
        self.probability = probability
        self.calls = 0

    def predict(self, _image: bytes) -> VisionPrediction:
        self.calls += 1
        classification = ClassificationResult(
            available=True,
            probability=self.probability,
        )
        return VisionPrediction(
            probability=self.probability,
            version=self.version,
            available=True,
            components_available=("classification",),
            classification=classification,
        )


class FailingVisionModel:
    version = "visual-failing-v1"

    def predict(self, _image: bytes) -> VisionPrediction:
        raise VisionOutputError("invalid model output")


def acceptable_quality() -> ImageQualityResult:
    return ImageQualityResult(
        is_acceptable=True,
        width=800,
        height=600,
        mime_type="image/jpeg",
    )


def fusion_model() -> LogisticLateFusionModel:
    return LogisticLateFusionModel(
        clinical_coefficient=2.0,
        visual_coefficient=2.0,
        intercept=-1.0,
        version="fusion-test-v1",
    )


def test_endpoint_service_uses_fusion_when_both_scores_exist() -> None:
    service = TriageService(
        vision_model=AvailableVisionModel(),
        fusion_model=fusion_model(),
    )
    result = service.run(
        TriagePayload.model_validate(valid_payload()),
        b"image",
        acceptable_quality(),
    )

    assert result.components_available == ["clinical", "visual", "fusion"]
    assert result.components_unavailable == {}
    assert result.scores.clinical is not None
    assert result.scores.visual == 0.8
    assert result.scores.combined is not None
    assert result.decision_basis == "fusion"


def test_image_quality_failure_never_runs_visual_or_invents_score() -> None:
    vision = AvailableVisionModel()
    service = TriageService(vision_model=vision, fusion_model=fusion_model())
    result = service.run(
        TriagePayload.model_validate(valid_payload()),
        b"image",
        ImageQualityResult(is_acceptable=False, reasons=["imagem_desfocada"]),
    )

    assert vision.calls == 0
    assert result.category == TriageCategory.inconclusivo
    assert result.scores.visual is None
    assert result.scores.combined is None
    assert result.components_unavailable["visual"] == "image_quality_failed"
    assert result.components_unavailable["fusion"] == "requires_clinical_and_visual_scores"
    assert result.decision_basis == "none"


def test_missing_clinical_data_prevents_fusion_but_preserves_visual_score() -> None:
    payload = valid_payload()
    payload["lesion"]["duration_days"] = None
    result = TriageService(
        vision_model=AvailableVisionModel(),
        fusion_model=fusion_model(),
    ).run(TriagePayload.model_validate(payload), b"image", acceptable_quality())

    assert result.category == TriageCategory.inconclusivo
    assert result.scores.clinical is None
    assert result.scores.visual == 0.8
    assert result.scores.combined is None
    assert result.components_available == ["visual"]
    assert result.components_unavailable["clinical"] == "missing_critical_clinical_data"


def test_visual_adapter_failure_is_reported_without_score() -> None:
    result = TriageService(
        vision_model=FailingVisionModel(),
        fusion_model=fusion_model(),
    ).run(
        TriagePayload.model_validate(valid_payload()),
        b"image",
        acceptable_quality(),
    )

    assert result.scores.visual is None
    assert result.scores.combined is None
    assert result.components_unavailable["visual"] == "visual_inference_failed"


def test_component_version_mismatch_disables_fusion() -> None:
    incompatible = LogisticLateFusionModel(
        clinical_coefficient=2.0,
        visual_coefficient=2.0,
        intercept=-1.0,
        version="fusion-incompatible-v1",
        clinical_model_version="different-clinical-version",
        visual_model_version="visual-test-v1",
    )
    result = TriageService(
        vision_model=AvailableVisionModel(),
        fusion_model=incompatible,
    ).run(
        TriagePayload.model_validate(valid_payload()),
        b"image",
        acceptable_quality(),
    )

    assert result.scores.combined is None
    assert result.components_unavailable["fusion"] == "component_version_mismatch"
    assert result.decision_basis == "clinical"
