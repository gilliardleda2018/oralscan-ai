import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd

from app.ml.clinical_features import PATIENT_ID_COLUMN
from app.ml.fusion_training import FusionTrainingConfig, train_late_fusion


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train and compare clinical, visual and late-fusion baselines."
    )
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--clinical-model-version", required=True)
    parser.add_argument("--visual-model-version", required=True)
    parser.add_argument("--artifact-root", type=Path, default=Path("models/artifacts"))
    parser.add_argument("--test-size", type=float, default=0.20)
    parser.add_argument("--threshold", type=float, default=0.50)
    parser.add_argument("--random-state", type=int, default=42)
    return parser.parse_args()


def file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    args = parse_args()
    frame = pd.read_csv(args.data, dtype={PATIENT_ID_COLUMN: "string"})
    result = train_late_fusion(
        frame,
        args.artifact_root,
        FusionTrainingConfig(
            version=args.version,
            clinical_model_version=args.clinical_model_version,
            visual_model_version=args.visual_model_version,
            test_size=args.test_size,
            threshold=args.threshold,
            random_state=args.random_state,
            source_data_sha256=file_sha256(args.data),
        ),
    )
    print(
        json.dumps(
            {
                "artifact_dir": str(result.artifact_dir),
                "metrics": result.metrics,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
