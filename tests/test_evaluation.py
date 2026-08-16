import numpy as np

from app.ml.evaluation import classification_metrics


def test_classification_metrics_use_expected_confusion_matrix() -> None:
    metrics = classification_metrics(
        np.array([0, 0, 1, 1]),
        np.array([0.1, 0.7, 0.8, 0.2]),
        threshold=0.5,
    )

    assert metrics["sensitivity"] == 0.5
    assert metrics["specificity"] == 0.5
    assert metrics["npv"] == 0.5
    assert metrics["ppv"] == 0.5
    assert metrics["auroc"] == 0.75
    assert metrics["auprc"] == 0.833333
    assert metrics["brier_score"] == 0.295


def test_single_class_metrics_are_explicitly_undefined() -> None:
    metrics = classification_metrics(
        np.array([0, 0]),
        np.array([0.1, 0.2]),
        threshold=0.5,
    )

    assert metrics["auroc"] is None
    assert metrics["auprc"] is None
    assert metrics["sensitivity"] is None
    assert metrics["ppv"] is None
