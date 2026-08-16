from enum import Enum
from pydantic import BaseModel, Field, model_validator


class Sex(str, Enum):
    feminino = "feminino"
    masculino = "masculino"
    outro = "outro"
    nao_informado = "nao_informado"


class SmokingStatus(str, Enum):
    nunca = "nunca"
    anterior = "anterior"
    atual = "atual"
    nao_informado = "nao_informado"


class AlcoholUse(str, Enum):
    nenhum = "nenhum"
    ocasional = "ocasional"
    frequente = "frequente"
    nao_informado = "nao_informado"


class LesionLocation(str, Enum):
    borda_lateral_lingua = "borda_lateral_lingua"
    ventre_lingua = "ventre_lingua"
    dorso_lingua = "dorso_lingua"
    assoalho_boca = "assoalho_boca"
    mucosa_jugal = "mucosa_jugal"
    gengiva = "gengiva"
    palato = "palato"
    labio = "labio"
    outra = "outra"
    nao_informada = "nao_informada"


class PatientData(BaseModel):
    age: int = Field(ge=0, le=120)
    sex: Sex = Sex.nao_informado
    immunosuppression: bool = False
    previous_head_neck_cancer: bool = False


class RiskFactors(BaseModel):
    smoking_status: SmokingStatus = SmokingStatus.nao_informado
    pack_years: float | None = Field(default=None, ge=0, le=300)
    alcohol_use: AlcoholUse = AlcoholUse.nao_informado
    occupational_sun_exposure: bool = False


class LesionData(BaseModel):
    location: LesionLocation = LesionLocation.nao_informada
    duration_days: int | None = Field(default=None, ge=0, le=3650)
    pain: bool = False
    bleeding: bool = False
    induration: bool = False
    growth: bool = False
    speech_change: bool = False
    swallowing_difficulty: bool = False
    neck_nodule: bool = False


class TriagePayload(BaseModel):
    patient: PatientData
    lesion: LesionData
    risk_factors: RiskFactors

    @model_validator(mode="after")
    def validate_pack_years(self) -> "TriagePayload":
        if self.risk_factors.smoking_status == SmokingStatus.nunca:
            self.risk_factors.pack_years = 0
        return self
