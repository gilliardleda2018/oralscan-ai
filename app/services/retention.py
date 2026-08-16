from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.core.config import settings
from app.db.models import Case
from app.services.private_storage import ImageStorage, private_image_storage


@dataclass(frozen=True)
class RetentionResult:
    cutoff: datetime
    matched_cases: int
    deleted_cases: int
    deleted_images: int
    storage_errors: int
    dry_run: bool


class RetentionService:
    def __init__(self, storage: ImageStorage | None = None) -> None:
        self.storage = storage or private_image_storage

    def purge(
        self,
        session: Session,
        *,
        dry_run: bool = True,
        now: datetime | None = None,
        retention_days: int | None = None,
    ) -> RetentionResult:
        days = settings.retention_days if retention_days is None else retention_days
        if days < 1:
            raise ValueError("Retention must be at least one day.")
        reference = now or datetime.now(timezone.utc)
        cutoff = reference - timedelta(days=days)
        cases = list(
            session.scalars(
                select(Case)
                .where(Case.created_at < cutoff)
                .options(selectinload(Case.images))
            ).unique()
        )
        image_uris = [image.private_uri for case in cases for image in case.images]
        if dry_run:
            return RetentionResult(cutoff, len(cases), 0, 0, 0, True)

        for case in cases:
            session.delete(case)
        session.commit()

        deleted_images = 0
        storage_errors = 0
        for uri in image_uris:
            try:
                self.storage.delete(uri)
                deleted_images += 1
            except (OSError, ValueError):
                storage_errors += 1
        return RetentionResult(
            cutoff,
            len(cases),
            len(cases),
            deleted_images,
            storage_errors,
            False,
        )
