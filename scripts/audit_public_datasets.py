from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.datasets.public_catalog import (  # noqa: E402
    audit_dataset_use,
    audit_training_selection,
    load_public_dataset_catalog,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit public oral-image datasets without downloading patient data."
    )
    parser.add_argument(
        "--catalog",
        type=Path,
        default=ROOT / "config" / "public_datasets.json",
    )
    parser.add_argument("--dataset", action="append", dest="datasets")
    parser.add_argument(
        "--purpose",
        choices=["exploration", "training", "benchmark", "reference"],
        default="exploration",
    )
    parser.add_argument(
        "--modality",
        choices=[
            "clinical_intraoral_photo",
            "histopathology",
            "radiology",
            "reference_atlas",
        ],
    )
    parser.add_argument("--commercial", action="store_true")
    parser.add_argument("--acknowledge-terms", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    catalog = load_public_dataset_catalog(args.catalog)
    selected = args.datasets or [entry.dataset_id for entry in catalog.datasets]

    if args.purpose == "training" and args.modality is not None:
        result = audit_training_selection(
            catalog,
            selected,
            modality=args.modality,
            commercial=args.commercial,
            acknowledge_terms=args.acknowledge_terms,
        )
        print(json.dumps(result.model_dump(mode="json"), indent=2, ensure_ascii=False))
        raise SystemExit(0 if result.allowed else 2)

    decisions = []
    for dataset_id in selected:
        entry = catalog.get(dataset_id)
        decisions.append(
            audit_dataset_use(
                entry,
                purpose=args.purpose,
                commercial=args.commercial,
                acknowledge_terms=args.acknowledge_terms,
                expected_modality=args.modality,
            ).model_dump(mode="json")
        )
    print(json.dumps(decisions, indent=2, ensure_ascii=False))
    raise SystemExit(0 if all(decision["allowed"] for decision in decisions) else 2)


if __name__ == "__main__":
    main()
