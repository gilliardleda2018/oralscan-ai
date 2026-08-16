import argparse
import json
from pathlib import Path
import sys

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from app.ml.clinical_features import PATIENT_ID_COLUMN
from app.ml.clinical_training import TrainingConfig, train_clinical_model


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train research-only clinical baselines with patient-level splits."
    )
    parser.add_argument("--data", type=Path, required=True, help="Anonymized CSV dataset")
    parser.add_argument("--version", required=True, help="Immutable artifact version")
    parser.add_argument(
        "--model",
        choices=["logistic_regression", "catboost", "all"],
        default="all",
    )
    parser.add_argument("--artifact-root", type=Path, default=Path("models/artifacts"))
    parser.add_argument("--test-size", type=float, default=0.20)
    parser.add_argument("--calibration-size", type=float, default=0.20)
    parser.add_argument("--threshold", type=float, default=0.50)
    parser.add_argument("--random-state", type=int, default=42)
    parser.add_argument("--catboost-iterations", type=int, default=200)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    frame = pd.read_csv(args.data, dtype={PATIENT_ID_COLUMN: "string"})
    model_kinds = (
        ["logistic_regression", "catboost"] if args.model == "all" else [args.model]
    )
    summaries = []
    for model_kind in model_kinds:
        result = train_clinical_model(
            frame,
            args.artifact_root,
            TrainingConfig(
                model_kind=model_kind,
                version=args.version,
                test_size=args.test_size,
                calibration_size=args.calibration_size,
                threshold=args.threshold,
                random_state=args.random_state,
                catboost_iterations=args.catboost_iterations,
            ),
        )
        summaries.append(
            {
                "model_kind": result.model_kind,
                "artifact_dir": str(result.artifact_dir),
                "metrics": result.metrics,
            }
        )
    print(json.dumps(summaries, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
