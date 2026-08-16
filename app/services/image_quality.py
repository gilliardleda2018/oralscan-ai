from io import BytesIO
import numpy as np
from PIL import Image, UnidentifiedImageError

from app.core.config import settings
from app.schemas.triage import ImageQualityMetrics, ImageQualityResult


ALLOWED_FORMATS = {"JPEG", "PNG", "WEBP"}
SATURATION_LOW = 5
SATURATION_HIGH = 250

RECAPTURE_GUIDANCE = {
    "arquivo_vazio": "Selecione uma fotografia da lesão e tente novamente.",
    "arquivo_acima_do_limite": "Reduza o tamanho do arquivo sem comprometer a resolução.",
    "arquivo_corrompido_ou_formato_invalido": "Capture uma nova foto em JPEG, PNG ou WebP.",
    "formato_nao_suportado": "Capture ou converta a foto para JPEG, PNG ou WebP.",
    "resolucao_insuficiente": "Aproxime-se da lesão e capture com maior resolução.",
    "imagem_desfocada": "Estabilize o dispositivo, toque para focar e capture novamente.",
    "imagem_muito_escura": "Aumente a iluminação uniforme sem usar sombras sobre a lesão.",
    "imagem_muito_clara": "Reduza a exposição e evite luz direta intensa.",
    "pixels_saturados_em_excesso": "Evite reflexos do flash e ajuste o ângulo da câmera.",
    "mime_type_incompativel": "Envie a foto com o tipo de arquivo correto.",
}


def _recapture_instruction(reasons: list[str]) -> str | None:
    if not reasons:
        return None
    guidance = [RECAPTURE_GUIDANCE[reason] for reason in reasons if reason in RECAPTURE_GUIDANCE]
    return " ".join(dict.fromkeys(guidance))


def _calculate_metrics(image: Image.Image) -> ImageQualityMetrics:
    grayscale = np.asarray(image.convert("L"), dtype=np.float32)
    center = grayscale[1:-1, 1:-1]
    laplacian = (
        grayscale[:-2, 1:-1]
        + grayscale[2:, 1:-1]
        + grayscale[1:-1, :-2]
        + grayscale[1:-1, 2:]
        - (4 * center)
    )
    laplacian_variance = float(np.var(laplacian)) if laplacian.size else 0.0
    mean_brightness = float(np.mean(grayscale))
    saturated = (grayscale <= SATURATION_LOW) | (grayscale >= SATURATION_HIGH)
    saturated_pixel_ratio = float(np.mean(saturated))
    return ImageQualityMetrics(
        laplacian_variance=round(laplacian_variance, 4),
        mean_brightness=round(mean_brightness, 4),
        saturated_pixel_ratio=round(saturated_pixel_ratio, 6),
    )


def assess_image_quality(content: bytes, content_type: str | None) -> ImageQualityResult:
    reasons: list[str] = []

    if not content:
        reasons = ["arquivo_vazio"]
        return ImageQualityResult(
            is_acceptable=False,
            reasons=reasons,
            recapture_instruction=_recapture_instruction(reasons),
        )

    max_bytes = settings.max_image_mb * 1024 * 1024
    if len(content) > max_bytes:
        reasons.append("arquivo_acima_do_limite")

    try:
        with Image.open(BytesIO(content)) as image:
            image.verify()
        with Image.open(BytesIO(content)) as image:
            width, height = image.size
            image_format = image.format
            metrics = _calculate_metrics(image)
    except (UnidentifiedImageError, OSError, ValueError, Image.DecompressionBombError):
        reasons = ["arquivo_corrompido_ou_formato_invalido"]
        return ImageQualityResult(
            is_acceptable=False,
            mime_type=content_type,
            reasons=reasons,
            recapture_instruction=_recapture_instruction(reasons),
        )

    if image_format not in ALLOWED_FORMATS:
        reasons.append("formato_nao_suportado")
    detected_mime_type = Image.MIME.get(image_format or "")
    if content_type and detected_mime_type and content_type.lower() != detected_mime_type.lower():
        reasons.append("mime_type_incompativel")
    if width < settings.min_image_width or height < settings.min_image_height:
        reasons.append("resolucao_insuficiente")
    if metrics.laplacian_variance < settings.min_laplacian_variance:
        reasons.append("imagem_desfocada")
    if metrics.mean_brightness < settings.min_mean_brightness:
        reasons.append("imagem_muito_escura")
    elif metrics.mean_brightness > settings.max_mean_brightness:
        reasons.append("imagem_muito_clara")
    if metrics.saturated_pixel_ratio > settings.max_saturated_pixel_ratio:
        reasons.append("pixels_saturados_em_excesso")

    return ImageQualityResult(
        is_acceptable=not reasons,
        width=width,
        height=height,
        mime_type=detected_mime_type or content_type,
        metrics=metrics,
        reasons=reasons,
        recapture_instruction=_recapture_instruction(reasons),
    )
