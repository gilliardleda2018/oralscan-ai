from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.db.models import Case, ClinicalAssessment, ImageRecord, Prediction


class CaseRepository:
    def add(self, session: Session, case: Case) -> None:
        session.add(case)

    def get_with_audit(self, session: Session, case_id: UUID) -> Case | None:
        statement = (
            select(Case)
            .where(Case.id == case_id)
            .options(
                selectinload(Case.clinical_assessments),
                selectinload(Case.images),
                selectinload(Case.predictions),
                selectinload(Case.labels),
            )
        )
        return session.scalar(statement)

    def list_for_queue(self, session: Session) -> list[Case]:
        statement = select(Case).options(
            selectinload(Case.images), selectinload(Case.predictions)
        )
        return list(session.scalars(statement).unique())


class ClinicalAssessmentRepository:
    def add(self, session: Session, assessment: ClinicalAssessment) -> None:
        session.add(assessment)


class ImageRepository:
    def add(self, session: Session, image: ImageRecord) -> None:
        session.add(image)

    def get_for_case(
        self, session: Session, case_id: UUID, image_id: UUID
    ) -> ImageRecord | None:
        return session.scalar(
            select(ImageRecord).where(
                ImageRecord.case_id == case_id, ImageRecord.id == image_id
            )
        )


class PredictionRepository:
    def add(self, session: Session, prediction: Prediction) -> None:
        session.add(prediction)
