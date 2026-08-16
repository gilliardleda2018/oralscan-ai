from hashlib import sha256
from uuid import UUID, uuid4

from sqlalchemy.orm import Session

from app.db.models import Case, ClinicalAssessment, ImageRecord, Prediction
from app.repositories.cases import (
    CaseRepository,
    ClinicalAssessmentRepository,
    ImageRepository,
    PredictionRepository,
)
from app.schemas.cases import (
    CaseAuditResponse,
    ImageAudit,
    PredictionAudit,
    PriorityQueueItem,
    PriorityQueueResponse,
)
from app.schemas.clinical import TriagePayload
from app.schemas.triage import ComponentScores, ImageQualityResult, TriageResponse
from app.services.private_storage import ImageStorage, private_image_storage


class CaseService:
    def __init__(self, storage: ImageStorage | None = None) -> None:
        self.cases = CaseRepository()
        self.assessments = ClinicalAssessmentRepository()
        self.images = ImageRepository()
        self.predictions = PredictionRepository()
        self.storage = storage or private_image_storage

    def persist_triage(
        self,
        session: Session,
        *,
        payload: TriagePayload,
        image_content: bytes,
        image_content_type: str | None,
        quality: ImageQualityResult,
        result: TriageResponse,
        pseudonymous_patient_id: UUID,
        consent_version: str,
    ) -> tuple[UUID, UUID]:
        case_id = uuid4()
        image_id = uuid4()
        prediction_id = uuid4()
        case_status = "inconclusive" if result.category.value == "inconclusivo" else "completed"

        case = Case(
            id=case_id,
            pseudonymous_patient_id=pseudonymous_patient_id,
            status=case_status,
            consent_version=consent_version,
        )
        assessment = self._assessment(case_id, payload)
        private_uri = self.storage.save(case_id, image_id, image_content)
        image = ImageRecord(
            id=image_id,
            case_id=case_id,
            private_uri=private_uri,
            sha256=sha256(image_content).hexdigest(),
            mime_type=quality.mime_type or image_content_type,
            width=quality.width,
            height=quality.height,
            quality_acceptable=quality.is_acceptable,
            quality_details=quality.model_dump(mode="json"),
        )
        prediction = Prediction(
            id=prediction_id,
            case_id=case_id,
            clinical_score=result.scores.clinical,
            visual_score=result.scores.visual,
            combined_score=result.scores.combined,
            category=result.category.value,
            component_versions=result.model_versions,
            contributing_factors=result.contributing_factors,
            limitations=result.limitations,
            components_available=result.components_available,
            components_unavailable=result.components_unavailable,
            decision_basis=result.decision_basis,
        )

        try:
            with session.begin():
                self.cases.add(session, case)
                self.assessments.add(session, assessment)
                self.images.add(session, image)
                self.predictions.add(session, prediction)
        except Exception:
            self.storage.delete(private_uri)
            raise

        return case_id, prediction_id

    def get_image(
        self, session: Session, case_id: UUID, image_id: UUID
    ) -> ImageRecord | None:
        return self.images.get_for_case(session, case_id, image_id)

    def get_priority_queue(
        self,
        session: Session,
        *,
        offset: int,
        limit: int,
        category: str | None = None,
    ) -> PriorityQueueResponse:
        priority = {
            "avaliacao_prioritaria": 1,
            "inconclusivo": 2,
            "baixa_suspeicao": 3,
        }
        items: list[PriorityQueueItem] = []
        for case in self.cases.list_for_queue(session):
            if not case.predictions:
                continue
            prediction = max(case.predictions, key=lambda item: item.created_at)
            if category is not None and prediction.category != category:
                continue
            score = prediction.combined_score
            if score is None:
                score = prediction.clinical_score
            items.append(
                PriorityQueueItem(
                    case_id=case.id,
                    created_at=case.created_at,
                    status=case.status,
                    category=prediction.category,
                    priority_rank=priority[prediction.category],
                    score=score,
                    contributing_factors=prediction.contributing_factors,
                    image_quality_acceptable=any(
                        image.quality_acceptable for image in case.images
                    ),
                )
            )
        items.sort(
            key=lambda item: (
                item.priority_rank,
                -(item.score if item.score is not None else -1),
                -item.created_at.timestamp(),
            )
        )
        return PriorityQueueResponse(
            items=items[offset : offset + limit],
            total=len(items),
            offset=offset,
            limit=limit,
        )

    def get_case(self, session: Session, case_id: UUID) -> CaseAuditResponse | None:
        case = self.cases.get_with_audit(session, case_id)
        if case is None:
            return None

        return CaseAuditResponse(
            id=case.id,
            pseudonymous_patient_id=case.pseudonymous_patient_id,
            created_at=case.created_at,
            status=case.status,
            consent_version=case.consent_version,
            clinical_assessment_count=len(case.clinical_assessments),
            images=[
                ImageAudit(
                    id=image.id,
                    created_at=image.created_at,
                    private_uri=image.private_uri,
                    sha256=image.sha256,
                    quality=ImageQualityResult.model_validate(image.quality_details),
                )
                for image in case.images
            ],
            predictions=[
                PredictionAudit(
                    id=prediction.id,
                    created_at=prediction.created_at,
                    category=prediction.category,
                    scores=ComponentScores(
                        clinical=prediction.clinical_score,
                        visual=prediction.visual_score,
                        combined=prediction.combined_score,
                    ),
                    component_versions=prediction.component_versions,
                    contributing_factors=prediction.contributing_factors,
                    components_available=prediction.components_available,
                    components_unavailable=prediction.components_unavailable,
                    decision_basis=prediction.decision_basis,
                )
                for prediction in case.predictions
            ],
            label_count=len(case.labels),
        )

    @staticmethod
    def _assessment(case_id: UUID, payload: TriagePayload) -> ClinicalAssessment:
        patient = payload.patient
        lesion = payload.lesion
        risks = payload.risk_factors
        return ClinicalAssessment(
            case_id=case_id,
            age=patient.age,
            sex=patient.sex.value,
            immunosuppression=patient.immunosuppression,
            previous_head_neck_cancer=patient.previous_head_neck_cancer,
            lesion_location=lesion.location.value,
            duration_days=lesion.duration_days,
            pain=lesion.pain,
            bleeding=lesion.bleeding,
            induration=lesion.induration,
            growth=lesion.growth,
            speech_change=lesion.speech_change,
            swallowing_difficulty=lesion.swallowing_difficulty,
            neck_nodule=lesion.neck_nodule,
            smoking_status=risks.smoking_status.value,
            pack_years=risks.pack_years,
            alcohol_use=risks.alcohol_use.value,
            occupational_sun_exposure=risks.occupational_sun_exposure,
            original_payload=payload.model_dump(mode="json"),
        )
