from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
from typing import Any
from uuid import uuid4

import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GroupShuffleSplit

from app.ml.clinical_features import (
    DIRECT_IDENTIFIER_COLUMNS,
    LEAKAGE_COLUMNS,
    PATIENT_ID_COLUMN,
    TARGET_COLUMN,
    normalize_column_name,
)
from app.ml.evaluation import classification_metrics


CLINICAL_SCORE_COLUMN = "clinical_score"
VISUAL_SCORE_COLUMN = "visual_score"
FUSION_FEATURES = [CLINICAL_SCORE_COLUMN, VISUAL_SCORE_COLUMN]
SCORE_PROVENANCE_COLUMN = "score_provenance"


@dataclass(frozen=True)
class FusionTrainingConfig:
    version: str
    clinical_model_version: str
    visual_model_version: str
    test_size: float = 0.20
    threshold: float = 0.50
    random_state: int = 42
    source_data_sha256: str | None = None


@dataclass(frozen=True)
class FusionTrainingResult:
    artifact_dir: Path
    metrics: dict[str, dict[str, Any]]
    split_patient_ids: dict[str, set[str]]


def validate_fusion_frame(frame: pd.DataFrame) -> None:
    required = {
        PATIENT_ID_COLUMN,
        TARGET_COLUMN,
        SCORE_PROVENANCE_COLUMN,
        *FUSION_FEATURES,
    }
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    normalized = {
        normalize_column_name(str(column)): str(column) for column in frame.columns
    }
    forbidden = [
        original
        for name, original in normalized.items()
        if name in DIRECT_IDENTIFIER_COLUMNS
        or any(leakage in name for leakage in LEAKAGE_COLUMNS)
    ]
    if forbidden:
        raise ValueError(
            f"Forbidden identifier or leakage columns: {', '.join(sorted(forbidden))}"
        )
    if frame[PATIENT_ID_COLUMN].isna().any():
        raise ValueError("pseudonymous_patient_id cannot be missing")
    if frame[TARGET_COLUMN].isna().any() or not set(
        frame[TARGET_COLUMN].unique()
    ).issubset({0, 1, False, True}):
        raise ValueError("target must be binary and cannot be missing")
    if frame[TARGET_COLUMN].nunique() != 2:
        raise ValueError("target must contain both classes")
    if frame.groupby(PATIENT_ID_COLUMN)[TARGET_COLUMN].nunique().gt(1).any():
        raise ValueError("Each patient must have one consistent target")
    if not frame[SCORE_PROVENANCE_COLUMN].eq("out_of_fold").all():
        raise ValueError("All component scores must have out_of_fold provenance")
    for column in FUSION_FEATURES:
        numeric = pd.to_numeric(frame[column], errors="coerce")
        if numeric.isna().any():
            raise ValueError(f"{column} must contain a score for every row")
        if not numeric.between(0, 1).all():
            raise ValueError(f"{column} must be between 0 and 1")


def _validate_config(config: FusionTrainingConfig) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", config.version):
        raise ValueError("version must be a safe identifier with at most 64 characters")
    if not config.clinical_model_version.strip() or not config.visual_model_version.strip():
        raise ValueError("Both component model versions are required")
    if not 0 < config.test_size < 1:
        raise ValueError("test_size must be between 0 and 1")
    if not 0 < config.threshold < 1:
        raise ValueError("threshold must be between 0 and 1")
    if config.source_data_sha256 is not None and not re.fullmatch(
        r"[a-fA-F0-9]{64}", config.source_data_sha256
    ):
        raise ValueError("source_data_sha256 must be a SHA-256 hexadecimal digest")


def _patient_split(
    frame: pd.DataFrame, config: FusionTrainingConfig
) -> tuple[pd.DataFrame, pd.DataFrame]:
    splitter = GroupShuffleSplit(
        n_splits=100,
        test_size=config.test_size,
        random_state=config.random_state,
    )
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


def train_late_fusion(
    frame: pd.DataFrame,
    artifact_root: str | Path,
    config: FusionTrainingConfig,
) -> FusionTrainingResult:
    _validate_config(config)
    validate_fusion_frame(frame)
    model_root = Path(artifact_root).resolve() / "fusion"
    target_dir = model_root / config.version
    if target_dir.exists():
        raise FileExistsError(f"Artifact version already exists: {target_dir}")
    train, test = _patient_split(frame, config)
    train_ids = set(train[PATIENT_ID_COLUMN].astype(str))
    test_ids = set(test[PATIENT_ID_COLUMN].astype(str))
    if train_ids & test_ids:
        raise RuntimeError("Patient leakage detected between train and test")

    estimator = LogisticRegression(
        class_weight="balanced",
        random_state=config.random_state,
        max_iter=2_000,
    )
    estimator.fit(train[FUSION_FEATURES], train[TARGET_COLUMN])
    fusion_probabilities = estimator.predict_proba(test[FUSION_FEATURES])[:, 1]
    metrics = {
        "clinical_only": classification_metrics(
            test[TARGET_COLUMN],
            test[CLINICAL_SCORE_COLUMN].to_numpy(),
            config.threshold,
        ),
        "visual_only": classification_metrics(
            test[TARGET_COLUMN],
            test[VISUAL_SCORE_COLUMN].to_numpy(),
            config.threshold,
        ),
        "late_fusion": classification_metrics(
            test[TARGET_COLUMN], fusion_probabilities, config.threshold
        ),
    }
    artifact = {
        "model_kind": "logistic_late_fusion",
        "version": config.version,
        "component_order": FUSION_FEATURES,
        "component_versions": {
            "clinical": config.clinical_model_version,
            "visual": config.visual_model_version,
        },
        "coefficients": estimator.coef_[0].tolist(),
        "intercept": float(estimator.intercept_[0]),
        "threshold": config.threshold,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "source_data_sha256": config.source_data_sha256,
        "score_provenance": "out_of_fold",
        "metrics": metrics,
        "split_summary": {
            "train": {
                "rows": len(train),
                "patients": len(train_ids),
                "positives": int(train[TARGET_COLUMN].sum()),
            },
            "test": {
                "rows": len(test),
                "patients": len(test_ids),
                "positives": int(test[TARGET_COLUMN].sum()),
            },
        },
        "limitations": [
            "Research baseline without external or clinical validation.",
            "Comparison uses one patient-level holdout split.",
            "Fusion requires both component scores and never imputes a missing score.",
        ],
    }

    staging_dir = model_root / f".{config.version}.{uuid4().hex}.tmp"
    staging_dir.mkdir(parents=True)
    try:
        (staging_dir / "fusion.json").write_text(
            json.dumps(artifact, indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )
        staging_dir.rename(target_dir)
    except Exception:
        if staging_dir.exists():
            shutil.rmtree(staging_dir)
        raise

    return FusionTrainingResult(
        artifact_dir=target_dir,
        metrics=metrics,
        split_patient_ids={"train": train_ids, "test": test_ids},
    )
