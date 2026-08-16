import io
import json
from PIL import Image, ImageDraw
from fastapi.testclient import TestClient


def make_image(width: int = 800, height: int = 600) -> bytes:
    buffer = io.BytesIO()
    image = Image.new("RGB", (width, height), (70, 70, 70))
    draw = ImageDraw.Draw(image)
    block_size = 20
    for y in range(0, height, block_size):
        for x in range(0, width, block_size):
            if ((x // block_size) + (y // block_size)) % 2:
                draw.rectangle(
                    (x, y, min(x + block_size - 1, width - 1), min(y + block_size - 1, height - 1)),
                    fill=(185, 185, 185),
                )
    image.save(buffer, format="JPEG", quality=95)
    return buffer.getvalue()


def valid_payload() -> dict:
    return {
        "patient": {"age": 58, "sex": "masculino"},
        "lesion": {
            "location": "borda_lateral_lingua",
            "duration_days": 30,
            "pain": False,
            "bleeding": True,
            "induration": True,
            "growth": True,
        },
        "risk_factors": {
            "smoking_status": "atual",
            "pack_years": 25,
            "alcohol_use": "frequente",
        },
    }


def test_prioritized_triage(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    response = client.post(
        "/api/v1/triage",
        data={"payload": json.dumps(valid_payload())},
        files={"image": ("lesion.jpg", make_image(), "image/jpeg")},
        headers=auth_headers["collector"],
    )
    assert response.status_code == 200
    body = response.json()
    assert body["category"] == "avaliacao_prioritaria"
    assert body["scores"]["visual"] is None
    assert body["scores"]["combined"] is None
    assert body["components_available"] == ["clinical"]
    assert body["components_unavailable"]["visual"] == "visual_classification_unavailable"
    assert body["decision_basis"] == "clinical"
    assert body["image_quality"]["is_acceptable"] is True
    assert body["image_quality"]["metrics"]["laplacian_variance"] > 0
    assert "Sistema experimental sem validação clínica." in body["limitations"]


def test_inconclusive_for_low_resolution(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    response = client.post(
        "/api/v1/triage",
        data={"payload": json.dumps(valid_payload())},
        files={"image": ("small.jpg", make_image(200, 200), "image/jpeg")},
        headers=auth_headers["collector"],
    )
    assert response.status_code == 200
    body = response.json()
    assert body["category"] == "inconclusivo"
    assert body["scores"]["visual"] is None
    assert body["components_unavailable"]["visual"] == "image_quality_failed"
