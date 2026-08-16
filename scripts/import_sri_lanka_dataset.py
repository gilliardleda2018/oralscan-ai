import argparse
import json
import os
from pathlib import Path
import sys

if __package__ in {None, ""}:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.datasets.sri_lanka import (  # noqa: E402
    import_sri_lanka_dataset,
    inspect_dataset_layout,
    load_import_config,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Inspect or import the restricted Peradeniya oral image dataset."
    )
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument(
        "--config",
        type=Path,
        default=Path("config/sri_lanka_dataset.example.json"),
    )
    parser.add_argument("--output-root", type=Path, default=Path("data/processed/sri_lanka"))
    parser.add_argument("--version")
    parser.add_argument("--inspect-only", action="store_true")
    parser.add_argument("--no-copy-images", action="store_true")
    parser.add_argument("--acknowledge-license", action="store_true")
    parser.add_argument(
        "--pseudonym-key-env",
        default="ORALSCAN_PSEUDONYM_KEY",
        help="Environment variable containing the secret pseudonymization key",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.inspect_only:
        print(json.dumps(inspect_dataset_layout(args.source), indent=2, ensure_ascii=False))
        return
    if not args.version:
        raise SystemExit("--version is required for import")
    pseudonym_key = os.getenv(args.pseudonym_key_env)
    if not pseudonym_key:
        raise SystemExit(f"Environment variable {args.pseudonym_key_env} is required")
    result = import_sri_lanka_dataset(
        args.source,
        args.output_root,
        version=args.version,
        config=load_import_config(args.config),
        pseudonym_key=pseudonym_key,
        acknowledge_license=args.acknowledge_license,
        copy_images=not args.no_copy_images,
    )
    print(
        json.dumps(
            {
                "output_dir": str(result.output_dir),
                "patient_count": result.patient_count,
                "image_count": result.image_count,
                "acceptable_image_count": result.acceptable_image_count,
            },
            indent=2,
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
