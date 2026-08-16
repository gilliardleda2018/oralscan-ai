import re
import unicodedata

import pandas as pd


PATIENT_ID_COLUMN = "pseudonymous_patient_id"
TARGET_COLUMN = "target"

NUMERIC_FEATURES = ["age", "duration_days", "pack_years"]
CATEGORICAL_FEATURES = [
    "sex",
    "lesion_location",
    "smoking_status",
    "alcohol_use",
]
BINARY_FEATURES = [
    "immunosuppression",
    "previous_head_neck_cancer",
    "occupational_sun_exposure",
    "pain",
    "bleeding",
    "induration",
    "growth",
    "speech_change",
    "swallowing_difficulty",
    "neck_nodule",
]
FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES + BINARY_FEATURES

DIRECT_IDENTIFIER_COLUMNS = {
    "name",
    "nome",
    "cpf",
    "phone",
    "telefone",
    "address",
    "endereco",
    "email",
}
LEAKAGE_COLUMNS = {
    "diagnosis",
    "diagnostico",
    "pathology_result",
    "biopsy_result",
    "resultado_biopsia",
    "treatment",
    "tratamento",
    "post_diagnosis_conduct",
}


def normalize_column_name(value: str) -> str:
    ascii_value = unicodedata.normalize("NFKD", value.casefold()).encode(
        "ascii", "ignore"
    ).decode("ascii")
    return re.sub(r"[^a-z0-9]+", "_", ascii_value).strip("_")


def validate_training_frame(frame: pd.DataFrame) -> None:
    required = {PATIENT_ID_COLUMN, TARGET_COLUMN, *FEATURE_COLUMNS}
    missing = sorted(required.difference(frame.columns))
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")

    normalized = {normalize_column_name(column): column for column in frame.columns}
    forbidden_names = [
        original
        for normalized_name, original in normalized.items()
        if normalized_name in DIRECT_IDENTIFIER_COLUMNS
        or any(leakage in normalized_name for leakage in LEAKAGE_COLUMNS)
    ]
    if forbidden_names:
        original_names = sorted(forbidden_names)
        raise ValueError(f"Forbidden identifier or leakage columns: {', '.join(original_names)}")

    if frame[PATIENT_ID_COLUMN].isna().any():
        raise ValueError("pseudonymous_patient_id cannot be missing")
    if not set(frame[TARGET_COLUMN].dropna().unique()).issubset({0, 1, False, True}):
        raise ValueError("target must be binary (0 or 1)")
    if frame[TARGET_COLUMN].isna().any():
        raise ValueError("target cannot be missing")
    if frame[TARGET_COLUMN].nunique() != 2:
        raise ValueError("target must contain both classes")
    inconsistent_targets = frame.groupby(PATIENT_ID_COLUMN)[TARGET_COLUMN].nunique().gt(1)
    if inconsistent_targets.any():
        raise ValueError("Each patient must have one consistent target")

    for column in BINARY_FEATURES:
        values = set(frame[column].dropna().unique())
        if not values.issubset({0, 1, False, True}):
            raise ValueError(f"{column} must contain only binary values")
