import json

from fastapi.testclient import TestClient

from tests.test_triage import make_image, valid_payload


def _submit(client: TestClient, headers: dict[str, str], payload: dict) -> dict:
    response = client.post(
        "/api/v1/triage",
        data={"payload": json.dumps(payload)},
        files={"image": ("lesion.jpg", make_image(), "image/jpeg")},
        headers=headers,
    )
    assert response.status_code == 200
    return response.json()


def test_specialist_queue_is_prioritized_and_filterable(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    high = _submit(client, auth_headers["collector"], valid_payload())
    low_payload = {
        "patient": {"age": 22, "sex": "nao_informado"},
        "lesion": {
            "location": "mucosa_jugal",
            "duration_days": 3,
        },
        "risk_factors": {
            "smoking_status": "nunca",
            "alcohol_use": "nenhum",
        },
    }
    low = _submit(client, auth_headers["collector"], low_payload)

    response = client.get(
        "/api/v1/specialist/queue", headers=auth_headers["specialist"]
    )
    assert response.status_code == 200
    queue = response.json()
    assert queue["total"] == 2
    assert queue["items"][0]["case_id"] == high["case_id"]
    assert queue["items"][0]["category"] == "avaliacao_prioritaria"
    assert queue["items"][1]["case_id"] == low["case_id"]
    assert queue["items"][0]["priority_rank"] < queue["items"][1]["priority_rank"]

    filtered = client.get(
        "/api/v1/specialist/queue?category=baixa_suspeicao",
        headers=auth_headers["specialist"],
    )
    assert filtered.status_code == 200
    assert filtered.json()["total"] == 1
    assert filtered.json()["items"][0]["case_id"] == low["case_id"]


def test_queue_rejects_non_specialist(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    response = client.get(
        "/api/v1/specialist/queue", headers=auth_headers["researcher"]
    )
    assert response.status_code == 403


def test_cors_allows_only_configured_frontend(client: TestClient) -> None:
    allowed = client.options(
        "/api/v1/triage",
        headers={
            "Origin": "http://frontend.test",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "authorization,content-type",
        },
    )
    assert allowed.status_code == 200
    assert allowed.headers["access-control-allow-origin"] == "http://frontend.test"

    denied = client.options(
        "/api/v1/triage",
        headers={
            "Origin": "http://untrusted.test",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert "access-control-allow-origin" not in denied.headers
