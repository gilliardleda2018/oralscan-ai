from dataclasses import dataclass

from app.schemas.clinical import AlcoholUse, LesionLocation, SmokingStatus, TriagePayload


CLINICAL_BASELINE_VERSION = "heuristic-baseline-0.1.0"


@dataclass(frozen=True)
class ClinicalScore:
    probability: float
    factors: list[str]
    missing_critical_data: bool


def score_clinical_risk(payload: TriagePayload) -> ClinicalScore:
    """Baseline heurístico para integração e testes, não validado clinicamente."""
    score = 0.05
    factors: list[str] = []
    lesion = payload.lesion
    patient = payload.patient
    risks = payload.risk_factors

    missing_critical = lesion.duration_days is None or lesion.location == LesionLocation.nao_informada

    if patient.age >= 50:
        score += 0.08
        factors.append("idade_igual_ou_superior_a_50")
    if patient.previous_head_neck_cancer:
        score += 0.18
        factors.append("historico_de_cancer_de_cabeca_e_pescoco")
    if patient.immunosuppression:
        score += 0.08
        factors.append("imunossupressao_informada")
    if risks.smoking_status == SmokingStatus.atual:
        score += 0.14
        factors.append("tabagismo_atual")
    elif risks.smoking_status == SmokingStatus.anterior:
        score += 0.07
        factors.append("tabagismo_anterior")
    if (risks.pack_years or 0) >= 20:
        score += 0.10
        factors.append("carga_tabagica_elevada")
    if risks.alcohol_use == AlcoholUse.frequente:
        score += 0.08
        factors.append("consumo_frequente_de_alcool")
    if lesion.duration_days is not None and lesion.duration_days >= 21:
        score += 0.16
        factors.append("persistencia_igual_ou_superior_a_21_dias")
    if lesion.location in {LesionLocation.borda_lateral_lingua, LesionLocation.assoalho_boca}:
        score += 0.10
        factors.append("localizacao_clinicamente_relevante")
    for active, weight, label in [
        (lesion.induration, 0.12, "endurecimento_relatado"),
        (lesion.growth, 0.10, "crescimento_relatado"),
        (lesion.bleeding, 0.08, "sangramento_relatado"),
        (lesion.speech_change, 0.08, "alteracao_da_fala"),
        (lesion.swallowing_difficulty, 0.10, "dificuldade_para_engolir"),
        (lesion.neck_nodule, 0.14, "nodulo_no_pescoco_relatado"),
    ]:
        if active:
            score += weight
            factors.append(label)

    return ClinicalScore(probability=min(round(score, 4), 0.99), factors=factors, missing_critical_data=missing_critical)
