from app.models.clinical_baseline import CLINICAL_BASELINE_VERSION, score_clinical_risk
from app.models.fusion import FusionModel, FusionPrediction, UnavailableFusionModel
from app.models.pytorch_vision import VisionAdapterError
from app.models.vision import MockVisionModel
from app.models.vision_contracts import VisionModel
from app.schemas.clinical import TriagePayload
from app.schemas.triage import (
    ComponentScores,
    ImageQualityResult,
    TriageCategory,
    TriageResponse,
)


class TriageService:
    def __init__(
        self,
        vision_model: VisionModel | None = None,
        fusion_model: FusionModel | None = None,
    ) -> None:
        self.vision_model = vision_model or MockVisionModel()
        self.fusion_model = fusion_model or UnavailableFusionModel()

    def run(
        self, payload: TriagePayload, image: bytes, quality: ImageQualityResult
    ) -> TriageResponse:
        clinical = score_clinical_risk(payload)
        clinical_score = None if clinical.missing_critical_data else clinical.probability
        vision = None
        visual_failure: str | None = None
        if quality.is_acceptable:
            try:
                vision = self.vision_model.predict(image)
            except VisionAdapterError:
                visual_failure = "visual_inference_failed"
        visual_score = (
            vision.probability
            if vision is not None
            and vision.classification.available
            and vision.probability is not None
            else None
        )
        expected_versions = self.fusion_model.component_versions
        version_mismatch = (
            expected_versions
            and (
                expected_versions.get("clinical") != CLINICAL_BASELINE_VERSION
                or expected_versions.get("visual") != self.vision_model.version
            )
        )
        if version_mismatch:
            fusion = FusionPrediction(
                probability=None,
                available=False,
                version=self.fusion_model.version,
                reason="component_version_mismatch",
            )
        else:
            fusion = self.fusion_model.predict(clinical_score, visual_score)
        fusion_available = fusion.available and fusion.probability is not None

        components_available: list[str] = []
        components_unavailable: dict[str, str] = {}
        if clinical_score is not None:
            components_available.append("clinical")
        else:
            components_unavailable["clinical"] = "missing_critical_clinical_data"
        if visual_score is not None:
            components_available.append("visual")
        elif not quality.is_acceptable:
            components_unavailable["visual"] = "image_quality_failed"
        elif visual_failure:
            components_unavailable["visual"] = visual_failure
        else:
            components_unavailable["visual"] = "visual_classification_unavailable"
        if fusion_available:
            components_available.append("fusion")
        else:
            components_unavailable["fusion"] = fusion.reason or "fusion_unavailable"

        if not quality.is_acceptable or clinical.missing_critical_data:
            category = TriageCategory.inconclusivo
            decision_basis = "none"
            action = (
                "Repetir ou completar a coleta e encaminhar para avaliação profissional "
                "conforme julgamento clínico."
            )
        else:
            decision_score = fusion.probability if fusion_available else clinical_score
            decision_threshold = self.fusion_model.threshold if fusion_available else 0.50
            if decision_score is not None and decision_score >= decision_threshold:
                category = TriageCategory.avaliacao_prioritaria
                decision_basis = "fusion" if fusion_available else "clinical"
                action = (
                    "Priorizar avaliação presencial por profissional habilitado; considerar "
                    "encaminhamento especializado."
                )
            else:
                category = TriageCategory.baixa_suspeicao
                decision_basis = "fusion" if fusion_available else "clinical"
                action = (
                    "Manter avaliação profissional e acompanhamento; procurar reavaliação "
                    "se houver persistência ou mudança."
                )

        limitations = [
            "Sistema experimental sem validação clínica.",
            "A saída não confirma nem exclui câncer.",
            "Biópsia e avaliação profissional permanecem necessárias quando indicadas.",
        ]
        if visual_score is None:
            limitations.append(
                "Componente de classificação visual indisponível nesta execução."
            )
        if not fusion_available:
            limitations.append("Fusão multimodal indisponível nesta execução.")

        return TriageResponse(
            category=category,
            scores=ComponentScores(
                clinical=clinical_score,
                visual=visual_score,
                combined=fusion.probability if fusion_available else None,
            ),
            image_quality=quality,
            contributing_factors=clinical.factors,
            model_versions={
                "clinical": CLINICAL_BASELINE_VERSION,
                "visual": self.vision_model.version,
                "fusion": self.fusion_model.version,
            },
            components_available=components_available,
            components_unavailable=components_unavailable,
            decision_basis=decision_basis,
            limitations=limitations,
            recommended_action=action,
        )
