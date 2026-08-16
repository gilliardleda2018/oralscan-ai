from app.core.config import settings
from app.models.fusion import (
    FusionModel,
    LogisticLateFusionModel,
    UnavailableFusionModel,
)


def create_fusion_model() -> FusionModel:
    if settings.fusion_artifact_path is None:
        return UnavailableFusionModel()
    return LogisticLateFusionModel.from_artifact(settings.fusion_artifact_path)
