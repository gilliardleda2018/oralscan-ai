import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.session import SessionLocal  # noqa: E402
from app.services.retention import RetentionService  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser(description="Apply the configured retention policy.")
    parser.add_argument("--execute", action="store_true", help="Delete matched records.")
    parser.add_argument("--days", type=int, help="Override RETENTION_DAYS.")
    args = parser.parse_args()
    with SessionLocal() as session:
        result = RetentionService().purge(
            session, dry_run=not args.execute, retention_days=args.days
        )
    print(json.dumps(asdict(result), default=str, indent=2))


if __name__ == "__main__":
    main()
