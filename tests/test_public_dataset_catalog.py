from pathlib import Path

import pytest
from pydantic import ValidationError

from app.datasets.public_catalog import (
    PublicDatasetCatalog,
    audit_dataset_use,
    audit_training_selection,
    load_public_dataset_catalog,
)


CATALOG_PATH = Path(__file__).parents[1] / "config" / "public_datasets.json"


def test_catalog_loads_with_unique_entries() -> None:
    catalog = load_public_dataset_catalog(CATALOG_PATH)

    assert catalog.catalog_version == "2026.08.11-v1"
    assert len(catalog.datasets) == 5
    assert catalog.get("memosa").image_count == 30039


def test_duplicate_dataset_ids_are_rejected() -> None:
    catalog = load_public_dataset_catalog(CATALOG_PATH)
    duplicate = catalog.model_dump(mode="json")
    duplicate["datasets"].append(duplicate["datasets"][0])

    with pytest.raises(ValidationError, match="dataset_id values must be unique"):
        PublicDatasetCatalog.model_validate(duplicate)


def test_reference_atlas_is_blocked_for_training() -> None:
    catalog = load_public_dataset_catalog(CATALOG_PATH)

    decision = audit_dataset_use(catalog.get("iarc-oral-atlas"), purpose="training")

    assert decision.allowed is False
    assert any("does not permit training" in blocker for blocker in decision.blockers)
    assert any("Patient-level identifiers" in blocker for blocker in decision.blockers)


def test_restricted_dataset_requires_terms_acknowledgement() -> None:
    catalog = load_public_dataset_catalog(CATALOG_PATH)
    entry = catalog.get("memosa")

    blocked = audit_dataset_use(entry, purpose="training")
    allowed = audit_dataset_use(
        entry,
        purpose="training",
        acknowledge_terms=True,
    )

    assert blocked.allowed is False
    assert allowed.allowed is True
    assert allowed.warnings


def test_mixed_commercial_rights_are_blocked() -> None:
    catalog = load_public_dataset_catalog(CATALOG_PATH)

    decision = audit_dataset_use(
        catalog.get("memosa"),
        purpose="training",
        commercial=True,
        acknowledge_terms=True,
    )

    assert decision.allowed is False
    assert any("Commercial rights" in blocker for blocker in decision.blockers)


def test_training_selection_rejects_mixed_modalities() -> None:
    catalog = load_public_dataset_catalog(CATALOG_PATH)

    decision = audit_training_selection(
        catalog,
        ["memosa", "ndb-ufes"],
        modality="clinical_intraoral_photo",
        acknowledge_terms=True,
    )

    assert decision.allowed is False
    assert any("Expected modality" in blocker for blocker in decision.blockers)


def test_smart_om_is_allowed_for_noncommercial_training() -> None:
    catalog = load_public_dataset_catalog(CATALOG_PATH)

    decision = audit_dataset_use(catalog.get("smart-om"), purpose="training")

    assert decision.allowed is True
    assert decision.warnings


def test_ndb_ufes_is_allowed_only_for_histopathology_training() -> None:
    catalog = load_public_dataset_catalog(CATALOG_PATH)
    entry = catalog.get("ndb-ufes")

    histopathology = audit_dataset_use(
        entry,
        purpose="training",
        expected_modality="histopathology",
    )
    clinical_photo = audit_dataset_use(
        entry,
        purpose="training",
        expected_modality="clinical_intraoral_photo",
    )

    assert histopathology.allowed is True
    assert clinical_photo.allowed is False
