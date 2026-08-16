import json

import numpy as np
import pandas as pd
import pytest

from app.ml.clinical_features import FEATURE_COLUMNS, validate_training_frame
from app.ml.clinical_training import (
    TrainingConfig,
    load_artifact,
    predict_probabilities,
    train_clinical_model,
)


def synthetic_training_frame(patient_count: int = 80) -> pd.DataFrame:
    rows = []
    for patient_index in range(patient_count):
        target = int(patient_index % 4 in {0, 1})
        for image_index in range(2):
            rows.append(
                {
                    "pseudonymous_patient_id": f"patient-{patient_index:03d}",
                    "target": target,
                    "age": 30 + (patient_index % 50),
                    "duration_days": 7 + (patient_index % 35),
                    "pack_years": float(patient_index % 30),
                    "sex": ["feminino", "masculino", "outro"][patient_index % 3],
                    "lesion_location": [
                        "borda_lateral_lingua",
                        "mucosa_jugal",
                        "gengiva",
                    ][patient_index % 3],
                    "smoking_status": ["nunca", "anterior", "atual"][patient_index % 3],
                    "alcohol_use": ["nenhum", "ocasional", "frequente"][patient_index % 3],
                    "immunosuppression": patient_index % 7 == 0,
                    "previous_head_neck_cancer": patient_index % 13 == 0,
                    "occupational_sun_exposure": patient_index % 5 == 0,
                    "pain": image_index == 1,
                    "bleeding": target == 1,
                    "induration": target == 1 and patient_index % 2 == 0,
                    "growth": target == 1,
                    "speech_change": patient_index % 11 == 0,
                    "swallowing_difficulty": patient_index % 17 == 0,
                    "neck_nodule": patient_index % 19 == 0,
                }
            )
    frame = pd.DataFrame(rows)
    frame.loc[3, "duration_days"] = np.nan
    frame.loc[5, "sex"] = np.nan
    frame.loc[7, "pack_years"] = np.nan
    frame["pain"] = frame["pain"].astype("boolean")
    frame.loc[9, "pain"] = pd.NA
    return frame


def assert_patient_splits_are_disjoint(split_ids: dict[str, set[str]]) -> None:
    assert split_ids["train"].isdisjoint(split_ids["calibration"])
    assert split_ids["train"].isdisjoint(split_ids["test"])
    assert split_ids["calibration"].isdisjoint(split_ids["test"])


@pytest.mark.parametrize(
    ("model_kind", "iterations"),
    [("logistic_regression", 10), ("catboost", 10)],
)
def test_trains_calibrated_versioned_artifact(
    tmp_path, model_kind: str, iterations: int
) -> None:
    frame = synthetic_training_frame()
    result = train_clinical_model(
        frame,
        tmp_path,
        TrainingConfig(
            model_kind=model_kind,
            version="test-1.0.0",
            catboost_iterations=iterations,
        ),
    )

    assert_patient_splits_are_disjoint(result.split_patient_ids)
    assert set(result.metrics) >= {
        "auroc",
        "auprc",
        "sensitivity",
        "specificity",
        "npv",
        "ppv",
        "brier_score",
    }
    assert set(result.subgroup_metrics) == {"sex", "age_band"}
    assert (result.artifact_dir / "model.joblib").is_file()
    report = json.loads((result.artifact_dir / "report.json").read_text(encoding="utf-8"))
    assert set(report["split_summary"]) == {"train", "calibration", "test"}
    assert "pseudonymous_patient_id" not in json.dumps(report)

    artifact = load_artifact(result.artifact_dir / "model.joblib")
    probabilities = predict_probabilities(artifact, frame.head(3))
    assert probabilities.shape == (3,)
    assert np.all((probabilities >= 0) & (probabilities <= 1))

    with pytest.raises(FileExistsError, match="already exists"):
        train_clinical_model(
            frame,
            tmp_path,
            TrainingConfig(
                model_kind=model_kind,
                version="test-1.0.0",
                catboost_iterations=iterations,
            ),
        )


@pytest.mark.parametrize(
    "forbidden_column",
    ["diagnosis", "diagnóstico_final", "pathology_result", "name", "cpf"],
)
def test_rejects_leakage_and_direct_identifiers(forbidden_column: str) -> None:
    frame = synthetic_training_frame()
    frame[forbidden_column] = "forbidden"

    with pytest.raises(ValueError, match="Forbidden identifier or leakage"):
        validate_training_frame(frame)


def test_feature_allowlist_excludes_target_and_diagnosis() -> None:
    assert "target" not in FEATURE_COLUMNS
    assert "diagnosis" not in FEATURE_COLUMNS
    assert "pathology_result" not in FEATURE_COLUMNS


def test_rejects_inconsistent_patient_targets() -> None:
    frame = synthetic_training_frame()
    patient_rows = frame.index[frame["pseudonymous_patient_id"] == "patient-000"]
    frame.loc[patient_rows[-1], "target"] = 0

    with pytest.raises(ValueError, match="one consistent target"):
        validate_training_frame(frame)
