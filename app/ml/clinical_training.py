from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from typing import Any, Literal
from uuid import uuid4

from catboost import CatBoostClassifier
import joblib
import numpy as np
import pandas as pd
from sklearn.base import BaseEstimator, ClassifierMixin
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler

from app.ml.clinical_features import (
    BINARY_FEATURES,
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    NUMERIC_FEATURES,
    PATIENT_ID_COLUMN,
    TARGET_COLUMN,
    validate_training_frame,
)
from app.ml.evaluation import classification_metrics, subgroup_report


ModelKind = Literal["logistic_regression", "catboost"]


# CatBoost < 1.2.9 does not expose the estimator tags required by
# scikit-learn 1.8+. Supported installations use CatBoost >= 1.2.9, but
# this adapter keeps existing research environments loadable long enough
# to upgrade without changing CatBoost training or prediction semantics.
if hasattr(CatBoostClassifier, "__sklearn_tags__"):
    SklearnCompatibleCatBoostClassifier = CatBoostClassifier
else:
    class SklearnCompatibleCatBoostClassifier(
        CatBoostClassifier, ClassifierMixin, BaseEstimator
    ):
        pass


@dataclass(frozen=True)
class TrainingConfig:
    model_kind: ModelKind
    version: str
    test_size: float = 0.20
    calibration_size: float = 0.20
    threshold: float = 0.50
    random_state: int = 42
    catboost_iterations: int = 200


@dataclass(frozen=True)
class TrainingResult:
    model_kind: ModelKind
    artifact_dir: Path
    metrics: dict[str, Any]
    subgroup_metrics: dict[str, Any]
    split_patient_ids: dict[str, set[str]]


def _validate_config(config: TrainingConfig) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", config.version):
        raise ValueError("version must be a safe identifier with at most 64 characters")
    if not 0 < config.test_size < 1:
        raise ValueError("test_size must be between 0 and 1")
    if not 0 < config.calibration_size < 1:
        raise ValueError("calibration_size must be between 0 and 1")
    if not 0 < config.threshold < 1:
        raise ValueError("threshold must be between 0 and 1")


def _group_split(
    frame: pd.DataFrame,
    *,
    test_size: float,
    random_state: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    splitter = GroupShuffleSplit(n_splits=100, test_size=test_size, random_state=random_state)
    for train_indices, test_indices in splitter.split(
        frame,
        frame[TARGET_COLUMN],
        groups=frame[PATIENT_ID_COLUMN],
    ):
        train = frame.iloc[train_indices].copy()
        test = frame.iloc[test_indices].copy()
        if train[TARGET_COLUMN].nunique() == 2 and test[TARGET_COLUMN].nunique() == 2:
            return train, test
    raise ValueError("Unable to create patient-level splits containing both target classes")


def _split_by_patient(
    frame: pd.DataFrame, config: TrainingConfig
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    train_calibration, test = _group_split(
        frame,
        test_size=config.test_size,
        random_state=config.random_state,
    )
    train, calibration = _group_split(
        train_calibration,
        test_size=config.calibration_size,
        random_state=config.random_state + 1,
    )
    patient_sets = [
        set(part[PATIENT_ID_COLUMN].astype(str)) for part in (train, calibration, test)
    ]
    if any(patient_sets[left] & patient_sets[right] for left, right in [(0, 1), (0, 2), (1, 2)]):
        raise RuntimeError("Patient leakage detected between train, calibration and test")
    return train, calibration, test


def _preprocessor() -> ColumnTransformer:
    numeric = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="median")),
            ("scaler", StandardScaler()),
        ]
    )
    categorical = Pipeline(
        steps=[
            ("imputer", SimpleImputer(strategy="most_frequent")),
            ("encoder", OneHotEncoder(handle_unknown="ignore", sparse_output=False)),
        ]
    )
    binary = Pipeline(
        steps=[
            (
                "to_float",
                FunctionTransformer(
                    _binary_to_float,
                    validate=False,
                    feature_names_out="one-to-one",
                ),
            ),
            ("imputer", SimpleImputer(strategy="most_frequent")),
        ]
    )
    return ColumnTransformer(
        transformers=[
            ("numeric", numeric, NUMERIC_FEATURES),
            ("categorical", categorical, CATEGORICAL_FEATURES),
            ("binary", binary, BINARY_FEATURES),
        ],
        remainder="drop",
    )


def _binary_to_float(values: Any) -> np.ndarray:
    frame = pd.DataFrame(values)
    converted = frame.apply(pd.to_numeric, errors="coerce")
    return converted.to_numpy(dtype=float, na_value=np.nan)


def _base_pipeline(config: TrainingConfig) -> Pipeline:
    if config.model_kind == "logistic_regression":
        estimator: Any = LogisticRegression(
            max_iter=2_000,
            class_weight="balanced",
            random_state=config.random_state,
        )
    elif config.model_kind == "catboost":
        estimator = SklearnCompatibleCatBoostClassifier(
            iterations=config.catboost_iterations,
            loss_function="Logloss",
            eval_metric="AUC",
            random_seed=config.random_state,
            auto_class_weights="Balanced",
            allow_writing_files=False,
            verbose=False,
            thread_count=1,
        )
    else:
        raise ValueError(f"Unsupported model kind: {config.model_kind}")
    return Pipeline(steps=[("preprocessor", _preprocessor()), ("estimator", estimator)])


def _calibrated_probabilities(
    pipeline: Pipeline,
    calibrator: LogisticRegression,
    frame: pd.DataFrame,
) -> np.ndarray:
    raw = pipeline.predict_proba(frame[FEATURE_COLUMNS])[:, 1]
    return calibrator.predict_proba(raw.reshape(-1, 1))[:, 1]


def predict_probabilities(artifact: dict[str, Any], frame: pd.DataFrame) -> np.ndarray:
    missing = sorted(set(FEATURE_COLUMNS).difference(frame.columns))
    if missing:
        raise ValueError(f"Missing inference columns: {', '.join(missing)}")
    return _calibrated_probabilities(
        artifact["pipeline"], artifact["calibrator"], frame
    )


def load_artifact(path: str | Path) -> dict[str, Any]:
    artifact = joblib.load(path)
    if artifact.get("feature_columns") != FEATURE_COLUMNS:
        raise ValueError("Artifact feature contract is incompatible")
    return artifact


def train_clinical_model(
    frame: pd.DataFrame,
    artifact_root: str | Path,
    config: TrainingConfig,
) -> TrainingResult:
    _validate_config(config)
    validate_training_frame(frame)
    model_root = Path(artifact_root) / config.model_kind
    target_dir = model_root / config.version
    if target_dir.exists():
        raise FileExistsError(f"Artifact version already exists: {target_dir}")
    train, calibration, test = _split_by_patient(frame, config)

    pipeline = _base_pipeline(config)
    pipeline.fit(train[FEATURE_COLUMNS], train[TARGET_COLUMN])
    calibration_raw = pipeline.predict_proba(calibration[FEATURE_COLUMNS])[:, 1]
    calibrator = LogisticRegression(random_state=config.random_state)
    calibrator.fit(calibration_raw.reshape(-1, 1), calibration[TARGET_COLUMN])

    artifact = {
        "model_kind": config.model_kind,
        "version": config.version,
        "feature_columns": FEATURE_COLUMNS,
        "threshold": config.threshold,
        "pipeline": pipeline,
        "calibrator": calibrator,
    }
    probabilities = predict_probabilities(artifact, test)
    metrics = classification_metrics(test[TARGET_COLUMN], probabilities, config.threshold)
    subgroups = subgroup_report(test, probabilities, config.threshold, TARGET_COLUMN)
    fraction_of_positives, mean_predicted_value = calibration_curve(
        test[TARGET_COLUMN], probabilities, n_bins=5, strategy="quantile"
    )

    patient_ids = {
        "train": set(train[PATIENT_ID_COLUMN].astype(str)),
        "calibration": set(calibration[PATIENT_ID_COLUMN].astype(str)),
        "test": set(test[PATIENT_ID_COLUMN].astype(str)),
    }
    split_summary = {
        name: {
            "rows": len(part),
            "patients": part[PATIENT_ID_COLUMN].nunique(),
            "positives": int(part[TARGET_COLUMN].sum()),
        }
        for name, part in {
            "train": train,
            "calibration": calibration,
            "test": test,
        }.items()
    }
    report = {
        "model_kind": config.model_kind,
        "version": config.version,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "metrics": metrics,
        "subgroups": subgroups,
        "calibration_curve": {
            "mean_predicted_probability": mean_predicted_value.tolist(),
            "observed_fraction_positive": fraction_of_positives.tolist(),
        },
        "split_summary": split_summary,
        "feature_columns": FEATURE_COLUMNS,
        "limitations": [
            "Research baseline without external or clinical validation.",
            "Metrics from a single patient-level holdout split.",
            "Subgroup estimates may be unstable when sample counts are small.",
        ],
    }

    temporary_dir = model_root / f".{config.version}.{uuid4().hex}.tmp"
    temporary_dir.mkdir(parents=True)
    try:
        joblib.dump(artifact, temporary_dir / "model.joblib")
        (temporary_dir / "report.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )
        temporary_dir.rename(target_dir)
    except Exception:
        for child in temporary_dir.iterdir():
            child.unlink()
        temporary_dir.rmdir()
        raise

    return TrainingResult(
        model_kind=config.model_kind,
        artifact_dir=target_dir,
        metrics=metrics,
        subgroup_metrics=subgroups,
        split_patient_ids=patient_ids,
    )
