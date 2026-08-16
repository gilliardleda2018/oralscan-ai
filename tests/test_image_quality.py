import io

from PIL import Image

from app.services.image_quality import assess_image_quality
from tests.test_triage import make_image


def encode_solid_image(value: int, width: int = 800, height: int = 600) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", (width, height), (value, value, value)).save(buffer, format="JPEG")
    return buffer.getvalue()


def test_accepts_detailed_well_exposed_image() -> None:
    result = assess_image_quality(make_image(), "image/jpeg")

    assert result.is_acceptable is True
    assert result.metrics is not None
    assert result.metrics.laplacian_variance >= 100
    assert 40 <= result.metrics.mean_brightness <= 215
    assert result.metrics.saturated_pixel_ratio <= 0.15
    assert result.reasons == []
    assert result.recapture_instruction is None


def test_rejects_blurred_image_with_guidance() -> None:
    result = assess_image_quality(encode_solid_image(128), "image/jpeg")

    assert result.is_acceptable is False
    assert "imagem_desfocada" in result.reasons
    assert result.recapture_instruction is not None
    assert "focar" in result.recapture_instruction


def test_rejects_dark_image() -> None:
    result = assess_image_quality(encode_solid_image(20), "image/jpeg")

    assert "imagem_muito_escura" in result.reasons


def test_rejects_overexposed_and_saturated_image() -> None:
    result = assess_image_quality(encode_solid_image(255), "image/jpeg")

    assert "imagem_muito_clara" in result.reasons
    assert "pixels_saturados_em_excesso" in result.reasons


def test_rejects_corrupted_file() -> None:
    result = assess_image_quality(b"not-an-image", "image/jpeg")

    assert result.is_acceptable is False
    assert result.metrics is None
    assert result.reasons == ["arquivo_corrompido_ou_formato_invalido"]
    assert result.recapture_instruction is not None


def test_rejects_mismatched_mime_type() -> None:
    result = assess_image_quality(make_image(), "image/png")

    assert "mime_type_incompativel" in result.reasons
