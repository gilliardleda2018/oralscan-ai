from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.datasets.figshare import acquire_figshare_archive  # noqa: E402
from app.datasets.public_catalog import load_public_dataset_catalog  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Acquire the official SMART-OM v1 archive with license and checksum checks."
    )
    parser.add_argument("--destination", type=Path, required=True)
    parser.add_argument("--acknowledge-license", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    catalog = load_public_dataset_catalog(ROOT / "config" / "public_datasets.json")
    entry = catalog.get("smart-om")
    result = acquire_figshare_archive(
        article_id=31341790,
        filename="SMART-OM.zip",
        destination_root=args.destination,
        dataset_id=entry.dataset_id,
        catalog_version=catalog.catalog_version,
        expected_license=entry.license_id,
        acknowledge_license=args.acknowledge_license,
    )
    print(
        json.dumps(
            {
                "dataset_dir": str(result.dataset_dir),
                "archive_path": str(result.archive_path),
                "receipt_path": str(result.receipt_path),
                "bytes": result.downloaded_bytes,
                "md5": result.md5,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
