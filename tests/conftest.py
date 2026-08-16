import os
from pathlib import Path
import base64
import hashlib
import json
import shutil
import tempfile


TEST_DATABASE = Path(tempfile.gettempdir()) / "oralscan-ai-tests.db"
TEST_STORAGE = Path(tempfile.gettempdir()) / "oralscan-ai-private-tests"


def _password_hash(password: str, username: str) -> str:
    salt = f"oralscan-test-{username}".encode()
    iterations = 100_000
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, iterations)
    return "$".join(
        (
            "pbkdf2_sha256",
            str(iterations),
            base64.urlsafe_b64encode(salt).decode(),
            base64.urlsafe_b64encode(digest).decode(),
        )
    )


TEST_PASSWORD = "correct-horse-research"
TEST_USERS = {
    role: {
        "password_hash": _password_hash(TEST_PASSWORD, role),
        "role": role,
    }
    for role in ("collector", "specialist", "researcher", "administrator")
}
os.environ["DATABASE_URL"] = f"sqlite+pysqlite:///{TEST_DATABASE.as_posix()}"
os.environ["IMAGE_STORAGE_BASE_URI"] = "private://test-oralscan"
os.environ["PRIVATE_STORAGE_ROOT"] = str(TEST_STORAGE)
os.environ["JWT_SECRET"] = "test-jwt-secret-with-at-least-32-characters"
os.environ["STORAGE_SIGNING_SECRET"] = "test-storage-secret-at-least-32-characters"
os.environ["AUTH_USERS_JSON"] = json.dumps(TEST_USERS)
os.environ["RATE_LIMIT_REQUESTS"] = "1000"
os.environ["CORS_ALLOWED_ORIGINS"] = "http://frontend.test"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.db.base import Base  # noqa: E402
from app.db.session import engine  # noqa: E402
from app.main import app  # noqa: E402
from app.core.rate_limit import rate_limiter  # noqa: E402


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@pytest.fixture
def auth_headers(client: TestClient) -> dict[str, dict[str, str]]:
    headers: dict[str, dict[str, str]] = {}
    for role in TEST_USERS:
        response = client.post(
            "/api/v1/auth/token",
            data={"username": role, "password": TEST_PASSWORD},
        )
        assert response.status_code == 200
        headers[role] = {"Authorization": f"Bearer {response.json()['access_token']}"}
    return headers


@pytest.fixture(autouse=True)
def reset_database() -> None:
    rate_limiter.reset()
    shutil.rmtree(TEST_STORAGE, ignore_errors=True)
    TEST_STORAGE.mkdir(parents=True, exist_ok=True)
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield
    Base.metadata.drop_all(engine)
    shutil.rmtree(TEST_STORAGE, ignore_errors=True)


def pytest_sessionfinish() -> None:
    engine.dispose()
    TEST_DATABASE.unlink(missing_ok=True)
    shutil.rmtree(TEST_STORAGE, ignore_errors=True)
