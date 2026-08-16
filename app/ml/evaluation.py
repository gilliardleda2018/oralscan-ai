from typing import Any

import numpy as np
import pandas as pd
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    roc_auc_score,
)


def _safe_ratio(numerator: int, denominator: int) -> float | None:
    if denominator == 0:
        return None
    return round(numerator / denominator, 6)


def classification_metrics(
    y_true: pd.Series | np.ndarray,
    probabilities: np.ndarray,
    threshold: float,
) -> dict[str, Any]:
    truth = np.asarray(y_true, dtype=int)
    predicted = (probabilities >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(truth, predicted, labels=[0, 1]).ravel()
    has_both_classes = len(np.unique(truth)) == 2
    return {
        "n": int(len(truth)),
        "positives": int(truth.sum()),
        "threshold": threshold,
        "auroc": round(float(roc_auc_score(truth, probabilities)), 6)
        if has_both_classes
        else None,
        "auprc": round(float(average_precision_score(truth, probabilities)), 6)
        if has_both_classes
        else None,
        "sensitivity": _safe_ratio(int(tp), int(tp + fn)),
        "specificity": _safe_ratio(int(tn), int(tn + fp)),
        "npv": _safe_ratio(int(tn), int(tn + fn)),
        "ppv": _safe_ratio(int(tp), int(tp + fp)),
        "brier_score": round(float(brier_score_loss(truth, probabilities)), 6),
    }


def subgroup_report(
    frame: pd.DataFrame,
    probabilities: np.ndarray,
    threshold: float,
    target_column: str,
) -> dict[str, dict[str, dict[str, Any]]]:
    evaluated = frame.copy()
    evaluated["_probability"] = probabilities
    evaluated["_age_band"] = pd.cut(
        evaluated["age"],
        bins=[-np.inf, 39, 59, np.inf],
        labels=["under_40", "40_to_59", "60_or_more"],
    ).astype(object)
    evaluated["_age_band"] = evaluated["_age_band"].fillna("missing")

    report: dict[str, dict[str, dict[str, Any]]] = {}
    for dimension in ["sex", "_age_band"]:
        dimension_name = "age_band" if dimension == "_age_band" else dimension
        report[dimension_name] = {}
        for value, group in evaluated.groupby(dimension, observed=True, dropna=False):
            label = "missing" if pd.isna(value) else str(value)
            report[dimension_name][label] = classification_metrics(
                group[target_column],
                group["_probability"].to_numpy(),
                threshold,
            )
    return report
