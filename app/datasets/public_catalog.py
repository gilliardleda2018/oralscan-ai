from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, model_validator


DatasetModality = Literal[
    "clinical_intraoral_photo",
    "histopathology",
    "radiology",
    "reference_atlas",
]
DatasetAccess = Literal["open", "restricted", "reference_only"]
CommercialUse = Literal["allowed", "prohibited", "mixed", "unknown"]
DatasetPurpose = Literal["exploration", "training", "benchmark", "reference"]
LabelBasis = Literal[
    "histopathology",
    "expert_consensus",
    "clinical_suspicion",
    "mixed",
]


class PublicDatasetEntry(BaseModel):
    dataset_id: str
    name: str
    source_url: HttpUrl
    publication_doi: str | None = None
    modalities: tuple[DatasetModality, ...]
    access: DatasetAccess
    license_id: str
    license_scope: str
    commercial_use: CommercialUse
    derivatives_allowed: bool | None
    requires_data_use_agreement: bool = False
    subject_count: int | None = Field(default=None, gt=0)
    image_count: int | None = Field(default=None, gt=0)
    patient_id_available: bool
    label_basis: tuple[LabelBasis, ...]
    annotations: tuple[str, ...] = ()
    permitted_uses: tuple[DatasetPurpose, ...]
    limitations: tuple[str, ...]

    @model_validator(mode="after")
    def validate_entry(self) -> "PublicDatasetEntry":
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,63}", self.dataset_id):
            raise ValueError("dataset_id must be a lowercase safe identifier")
        if len(set(self.modalities)) != len(self.modalities):
            raise ValueError("modalities cannot contain duplicates")
        if not self.modalities:
            raise ValueError("at least one modality is required")
        if not self.label_basis:
            raise ValueError("at least one label basis is required")
        if not self.permitted_uses:
            raise ValueError("at least one permitted use is required")
        if not self.limitations:
            raise ValueError("at least one limitation must be documented")
        if self.access == "reference_only" and set(self.permitted_uses) != {"reference"}:
            raise ValueError("reference-only datasets can only permit reference use")
        return self


class PublicDatasetCatalog(BaseModel):
    catalog_version: str
    updated_at: str
    datasets: tuple[PublicDatasetEntry, ...]

    @model_validator(mode="after")
    def validate_unique_ids(self) -> "PublicDatasetCatalog":
        identifiers = [entry.dataset_id for entry in self.datasets]
        if len(identifiers) != len(set(identifiers)):
            raise ValueError("dataset_id values must be unique")
        return self

    def get(self, dataset_id: str) -> PublicDatasetEntry:
        for entry in self.datasets:
            if entry.dataset_id == dataset_id:
                return entry
        raise KeyError(f"Unknown public dataset: {dataset_id}")


class DatasetUseDecision(BaseModel):
    dataset_id: str
    purpose: DatasetPurpose
    allowed: bool
    blockers: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


class DatasetSelectionDecision(BaseModel):
    dataset_ids: tuple[str, ...]
    modality: DatasetModality
    allowed: bool
    blockers: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()


def load_public_dataset_catalog(path: str | Path) -> PublicDatasetCatalog:
    content = json.loads(Path(path).read_text(encoding="utf-8"))
    return PublicDatasetCatalog.model_validate(content)


def audit_dataset_use(
    entry: PublicDatasetEntry,
    *,
    purpose: DatasetPurpose,
    commercial: bool = False,
    acknowledge_terms: bool = False,
    expected_modality: DatasetModality | None = None,
) -> DatasetUseDecision:
    blockers: list[str] = []
    warnings: list[str] = []

    if purpose not in entry.permitted_uses:
        blockers.append(f"The catalog does not permit {purpose} use")
    if expected_modality is not None and expected_modality not in entry.modalities:
        blockers.append(
            f"Expected modality {expected_modality}, got {', '.join(entry.modalities)}"
        )
    if purpose in {"training", "benchmark"} and not entry.patient_id_available:
        blockers.append("Patient-level identifiers are unavailable for leakage-safe splits")
    if purpose in {"training", "benchmark"} and entry.access == "restricted":
        if not acknowledge_terms:
            blockers.append("Restricted access and data-use terms must be acknowledged")
    if purpose == "training" and entry.derivatives_allowed is not True:
        blockers.append("Derivative/model-training permission is not confirmed")
    if commercial:
        if entry.commercial_use == "prohibited":
            blockers.append("The dataset prohibits commercial use")
        elif entry.commercial_use in {"mixed", "unknown"}:
            blockers.append("Commercial rights are mixed or unconfirmed")

    if "mixed" in entry.label_basis:
        warnings.append("Labels mix clinical and histopathological confirmation")
    if "clinical_suspicion" in entry.label_basis:
        warnings.append("Clinical-suspicion labels are not diagnostic ground truth")
    if "histopathology" in entry.modalities:
        warnings.append("Histopathology cannot validate a smartphone-photo model directly")

    return DatasetUseDecision(
        dataset_id=entry.dataset_id,
        purpose=purpose,
        allowed=not blockers,
        blockers=tuple(blockers),
        warnings=tuple(warnings),
    )


def audit_training_selection(
    catalog: PublicDatasetCatalog,
    dataset_ids: list[str],
    *,
    modality: DatasetModality,
    commercial: bool = False,
    acknowledge_terms: bool = False,
) -> DatasetSelectionDecision:
    if not dataset_ids:
        raise ValueError("Select at least one dataset")
    if len(dataset_ids) != len(set(dataset_ids)):
        raise ValueError("Dataset selection contains duplicates")

    blockers: list[str] = []
    warnings: list[str] = []
    for dataset_id in dataset_ids:
        entry = catalog.get(dataset_id)
        decision = audit_dataset_use(
            entry,
            purpose="training",
            commercial=commercial,
            acknowledge_terms=acknowledge_terms,
            expected_modality=modality,
        )
        blockers.extend(f"{dataset_id}: {message}" for message in decision.blockers)
        warnings.extend(f"{dataset_id}: {message}" for message in decision.warnings)

    return DatasetSelectionDecision(
        dataset_ids=tuple(dataset_ids),
        modality=modality,
        allowed=not blockers,
        blockers=tuple(blockers),
        warnings=tuple(warnings),
    )
