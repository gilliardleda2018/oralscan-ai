from uuid import uuid4

import pytest
from sqlalchemy import inspect, select

from app.api.routes import case_service
from app.db.base import Base
from app.db.models import Case, ClinicalAssessment, ImageRecord, Prediction
from app.db.session import SessionLocal, engine
from app.schemas.clinical import TriagePayload
from app.schemas.triage import ImageQualityResult
from app.services.triage_service import TriageService
from tests.test_triage import make_image, valid_payload
from tests.conftest import TEST_STORAGE


def test_triage_creates_readable_audit_case(client, auth_headers) -> None:
    patient_id = uuid4()
    response = client.post(
        "/api/v1/triage",
        data={
            "payload": __import__("json").dumps(valid_payload()),
            "pseudonymous_patient_id": str(patient_id),
            "consent_version": "consent-2026-01",
        },
        files={"image": ("lesion.jpg", make_image(), "image/jpeg")},
        headers=auth_headers["collector"],
    )

    assert response.status_code == 200
    created = response.json()
    assert created["case_id"]
    assert created["prediction_id"]

    read = client.get(
        f"/api/v1/cases/{created['case_id']}",
        headers=auth_headers["specialist"],
    )
    assert read.status_code == 200
    case = read.json()
    assert case["pseudonymous_patient_id"] == str(patient_id)
    assert case["consent_version"] == "consent-2026-01"
    assert case["clinical_assessment_count"] == 1
    assert len(case["images"]) == 1
    assert len(case["images"][0]["sha256"]) == 64
    assert case["images"][0]["private_uri"].startswith("private://test-oralscan/")
    assert len(case["predictions"]) == 1
    assert case["predictions"][0]["id"] == created["prediction_id"]
    assert case["predictions"][0]["components_available"] == ["clinical"]
    assert case["predictions"][0]["components_unavailable"]["visual"] == (
        "visual_classification_unavailable"
    )
    assert case["predictions"][0]["decision_basis"] == "clinical"


def test_case_persistence_rolls_back_all_records(monkeypatch: pytest.MonkeyPatch) -> None:
    payload = TriagePayload.model_validate(valid_payload())
    image = make_image()
    quality = ImageQualityResult(
        is_acceptable=True,
        width=800,
        height=600,
        mime_type="image/jpeg",
    )
    result = TriageService().run(payload, image, quality)

    def fail_prediction(*_args, **_kwargs) -> None:
        raise RuntimeError("simulated persistence failure")

    monkeypatch.setattr(case_service.predictions, "add", fail_prediction)
    with SessionLocal() as session:
        with pytest.raises(RuntimeError, match="simulated persistence failure"):
            case_service.persist_triage(
                session,
                payload=payload,
                image_content=image,
                image_content_type="image/jpeg",
                quality=quality,
                result=result,
                pseudonymous_patient_id=uuid4(),
                consent_version="test-consent",
            )

    with SessionLocal() as session:
        assert session.scalar(select(Case)) is None
        assert session.scalar(select(ClinicalAssessment)) is None
        assert session.scalar(select(ImageRecord)) is None
        assert session.scalar(select(Prediction)) is None
    assert not any(path.is_file() for path in TEST_STORAGE.rglob("*"))


def test_schema_has_no_direct_identifier_columns() -> None:
    forbidden = {"name", "nome", "cpf", "phone", "telefone", "address", "endereco"}
    inspector = inspect(engine)
    for table_name in Base.metadata.tables:
        columns = {column["name"].lower() for column in inspector.get_columns(table_name)}
        assert columns.isdisjoint(forbidden)
