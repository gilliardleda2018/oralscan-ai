from datetime import datetime, timedelta, timezone
import json
import logging
from uuid import UUID

import pytest
from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.core.rate_limit import InMemoryRateLimiter
from app.core.security import AuthenticatedUser, Role, create_access_token
from app.db.models import Case, ImageRecord
from app.db.session import SessionLocal
from tests.conftest import TEST_PASSWORD, TEST_STORAGE
from tests.test_triage import make_image, valid_payload


def _create_case(client: TestClient, headers: dict[str, str]) -> dict:
    response = client.post(
        "/api/v1/triage",
        data={"payload": json.dumps(valid_payload())},
        files={"image": ("lesion.jpg", make_image(), "image/jpeg")},
        headers=headers,
    )
    assert response.status_code == 200
    return response.json()


def test_protected_routes_require_bearer_token(client: TestClient) -> None:
    response = client.get("/api/v1/cases/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


def test_login_rejects_invalid_password(client: TestClient) -> None:
    response = client.post(
        "/api/v1/auth/token",
        data={"username": "collector", "password": "wrong-password-value"},
    )
    assert response.status_code == 401
    assert "access_token" not in response.text


def test_expired_jwt_is_rejected(client: TestClient) -> None:
    token = create_access_token(
        AuthenticatedUser("collector", Role.COLLECTOR),
        now=datetime.now(timezone.utc) - timedelta(hours=2),
    )
    response = client.get(
        "/api/v1/cases/00000000-0000-0000-0000-000000000000",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 401


def test_rbac_separates_collection_and_case_review(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    created = _create_case(client, auth_headers["collector"])
    case_url = f"/api/v1/cases/{created['case_id']}"

    assert client.get(case_url, headers=auth_headers["collector"]).status_code == 403
    assert client.get(case_url, headers=auth_headers["specialist"]).status_code == 200
    assert client.get(case_url, headers=auth_headers["researcher"]).status_code == 200
    assert client.get(case_url, headers=auth_headers["administrator"]).status_code == 200


def test_private_image_requires_short_lived_signed_url(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    image_content = make_image()
    created = _create_case(client, auth_headers["collector"])
    with SessionLocal() as session:
        image = session.scalar(
            select(ImageRecord).where(
                ImageRecord.case_id == UUID(created["case_id"])
            )
        )
        assert image is not None
        image_id = image.id
    access = client.post(
        f"/api/v1/cases/{created['case_id']}/images/{image_id}/access-url",
        headers=auth_headers["specialist"],
    )
    assert access.status_code == 200
    signed_url = access.json()["url"]
    assert "private://" not in signed_url

    download = client.get(signed_url)
    assert download.status_code == 200
    assert download.content == image_content
    assert client.get(f"{signed_url}x").status_code == 401


def test_rate_limiter_returns_retry_after() -> None:
    limiter = InMemoryRateLimiter(limit=2, window_seconds=60)
    assert limiter.check("subject", now=10).remaining == 1
    assert limiter.check("subject", now=11).remaining == 0
    with pytest.raises(HTTPException) as exc_info:
        limiter.check("subject", now=12)
    assert exc_info.value.status_code == 429
    assert exc_info.value.headers["Retry-After"] == "58"


def test_request_logs_do_not_include_credentials_or_payload(
    client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    secret_marker = "sensitive-clinical-marker"
    caplog.set_level(logging.INFO, logger="oralscan.requests")
    client.post(
        "/api/v1/auth/token",
        data={"username": "collector", "password": TEST_PASSWORD},
        headers={"Authorization": "Bearer should-never-be-logged"},
    )
    client.get(f"/health?note={secret_marker}")
    messages = " ".join(record.getMessage() for record in caplog.records)
    assert TEST_PASSWORD not in messages
    assert "should-never-be-logged" not in messages
    assert secret_marker not in messages
    assert "request_completed" in messages


def test_retention_is_dry_run_by_default_and_admin_only(
    client: TestClient, auth_headers: dict[str, dict[str, str]]
) -> None:
    created = _create_case(client, auth_headers["collector"])
    with SessionLocal() as session:
        case = session.get(Case, UUID(created["case_id"]))
        assert case is not None
        case.created_at = datetime.now(timezone.utc) - timedelta(days=500)
        session.commit()

    url = "/api/v1/admin/retention/purge"
    assert client.post(url, headers=auth_headers["researcher"]).status_code == 403
    dry_run = client.post(url, headers=auth_headers["administrator"])
    assert dry_run.status_code == 200
    assert dry_run.json()["matched_cases"] == 1
    assert dry_run.json()["deleted_cases"] == 0
    assert any(TEST_STORAGE.rglob("*"))

    executed = client.post(
        f"{url}?dry_run=false", headers=auth_headers["administrator"]
    )
    assert executed.status_code == 200
    assert executed.json()["deleted_cases"] == 1
    assert executed.json()["deleted_images"] == 1
    with SessionLocal() as session:
        assert session.get(Case, UUID(created["case_id"])) is None
    assert not any(path.is_file() for path in TEST_STORAGE.rglob("*"))
