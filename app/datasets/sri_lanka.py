from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import hmac
import json
from pathlib import Path
import re
import shutil
from typing import Any
from uuid import UUID, uuid4

from pydantic import BaseModel, Field, model_validator

from app.ml.clinical_features import (
    BINARY_FEATURES,
    CATEGORICAL_FEATURES,
    FEATURE_COLUMNS,
    NUMERIC_FEATURES,
    PATIENT_ID_COLUMN,
    TARGET_COLUMN,
)
from app.services.image_quality import assess_image_quality


SUPPORTED_IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
MIME_BY_SUFFIX = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


class PatientColumns(BaseModel):
    patient_id: str
    age: str
    sex: str
    smoking: str
    alcohol: str
    betel_quid: str | None = None
    total_images: str | None = None


class ImageColumns(BaseModel):
    image_id: str
    category: str
    clinical_diagnosis: str
    annotated_regions: str | None = None
    file_name: str | None = None
    patient_id: str | None = None


class DatasetFiles(BaseModel):
    patients: str = "Patientwise_data.csv"
    images: str = "Imagewise_data.csv"
    annotations: str = "Annotation.json"
    image_directory: str = "Images"


class ValueMaps(BaseModel):
    sex: dict[str, str]
    smoking_status: dict[str, str]
    alcohol_use: dict[str, str]
    boolean: dict[str, bool]
    target: dict[str, int]

    @model_validator(mode="after")
    def validate_targets(self) -> "ValueMaps":
        if not self.target or not set(self.target.values()).issubset({0, 1}):
            raise ValueError("All target mappings must be binary")
        return self


class ExpectedCounts(BaseModel):
    patients: int = Field(gt=0)
    images: int = Field(gt=0)
    coco_images: int = Field(gt=0)
    categories: dict[str, int]


class SriLankaImportConfig(BaseModel):
    dataset_name: str = "Peradeniya oral cavity images"
    source_doi: str = "10.5281/zenodo.10664056"
    publication_doi: str = "10.1016/j.oraloncology.2024.106946"
    license: str = "CC BY-NC-ND 4.0; restricted access"
    files: DatasetFiles = Field(default_factory=DatasetFiles)
    patient_columns: PatientColumns
    image_columns: ImageColumns
    value_maps: ValueMaps
    expected_counts: ExpectedCounts | None = None
    histopathology_confirmation_rates: dict[str, float] = Field(default_factory=dict)
    image_patient_id_regex: str | None = None
    require_coco_match: bool = True

    @model_validator(mode="after")
    def validate_patient_join(self) -> "SriLankaImportConfig":
        if self.image_columns.patient_id is None and self.image_patient_id_regex is None:
            raise ValueError(
                "Configure image_columns.patient_id or image_patient_id_regex"
            )
        if self.image_patient_id_regex is not None:
            compiled = re.compile(self.image_patient_id_regex)
            if "patient_id" not in compiled.groupindex:
                raise ValueError("image_patient_id_regex needs a named patient_id group")
        if any(
            rate < 0 or rate > 1
            for rate in self.histopathology_confirmation_rates.values()
        ):
            raise ValueError("Histopathology confirmation rates must be in [0, 1]")
        return self


@dataclass(frozen=True)
class ImportResult:
    output_dir: Path
    patient_count: int
    image_count: int
    acceptable_image_count: int


def load_import_config(path: str | Path) -> SriLankaImportConfig:
    content = json.loads(Path(path).read_text(encoding="utf-8"))
    return SriLankaImportConfig.model_validate(content)


def inspect_dataset_layout(
    source_dir: str | Path, files: DatasetFiles | None = None
) -> dict[str, Any]:
    source = Path(source_dir).resolve()
    selected = files or DatasetFiles()
    patient_csv = source / selected.patients
    image_csv = source / selected.images
    annotation_json = source / selected.annotations
    image_directory = source / selected.image_directory
    patient_rows = _read_csv(patient_csv)
    image_rows = _read_csv(image_csv)
    coco = json.loads(annotation_json.read_text(encoding="utf-8"))
    image_files = [
        path
        for path in image_directory.rglob("*")
        if path.is_file() and path.suffix.casefold() in SUPPORTED_IMAGE_SUFFIXES
    ]
    return {
        "patient_csv": {
            "path": selected.patients,
            "columns": list(patient_rows[0]) if patient_rows else [],
            "rows": len(patient_rows),
        },
        "image_csv": {
            "path": selected.images,
            "columns": list(image_rows[0]) if image_rows else [],
            "rows": len(image_rows),
        },
        "coco": {
            "path": selected.annotations,
            "images": len(coco.get("images", [])),
            "annotations": len(coco.get("annotations", [])),
            "categories": [
                {"id": category.get("id"), "name": category.get("name")}
                for category in coco.get("categories", [])
            ],
        },
        "image_directory": {
            "path": selected.image_directory,
            "files": len(image_files),
            "extensions": sorted({path.suffix.casefold() for path in image_files}),
        },
    }


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames is None:
            raise ValueError(f"CSV has no header: {path}")
        return [dict(row) for row in reader]


def _require_columns(
    rows: list[dict[str, str]], columns: list[str | None], source: Path
) -> None:
    if not rows:
        raise ValueError(f"CSV has no rows: {source}")
    available = set(rows[0])
    required = {column for column in columns if column is not None}
    missing = sorted(required.difference(available))
    if missing:
        raise ValueError(f"Missing columns in {source.name}: {', '.join(missing)}")


def _normalized_map(mapping: dict[str, Any]) -> dict[str, Any]:
    return {str(key).strip().casefold(): value for key, value in mapping.items()}


def _mapped_value(value: str | None, mapping: dict[str, Any], field: str) -> Any:
    normalized = _normalized_map(mapping)
    key = (value or "").strip().casefold()
    if key not in normalized:
        raise ValueError(f"Unmapped value for {field}: {value!r}")
    return normalized[key]


def _optional_integer(value: str | None, field: str) -> int | None:
    if value is None or not value.strip():
        return None
    try:
        return int(float(value))
    except ValueError as exc:
        raise ValueError(f"Invalid integer for {field}: {value!r}") from exc


def _pseudonymous_uuid(secret: bytes, namespace: str, source_id: str) -> str:
    digest = hmac.new(secret, f"{namespace}:{source_id}".encode(), sha256).hexdigest()
    return str(UUID(hex=digest[:32]))


def _file_sha256(path: Path) -> str:
    digest = sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _image_index(root: Path) -> tuple[dict[str, Path], dict[str, list[Path]]]:
    by_name: dict[str, Path] = {}
    by_stem: dict[str, list[Path]] = {}
    for path in root.rglob("*"):
        if not path.is_file() or path.suffix.casefold() not in SUPPORTED_IMAGE_SUFFIXES:
            continue
        name_key = path.name.casefold()
        if name_key in by_name:
            raise ValueError(f"Duplicate image filename: {path.name}")
        by_name[name_key] = path
        by_stem.setdefault(path.stem.casefold(), []).append(path)
    return by_name, by_stem


def _resolve_image(
    requested: str,
    by_name: dict[str, Path],
    by_stem: dict[str, list[Path]],
) -> Path:
    requested_name = Path(requested).name.casefold()
    if requested_name in by_name:
        return by_name[requested_name]
    candidates = by_stem.get(Path(requested_name).stem, [])
    if len(candidates) == 1:
        return candidates[0]
    if len(candidates) > 1:
        raise ValueError(f"Ambiguous image identifier: {requested}")
    raise ValueError(f"Image file not found: {requested}")


def _coco_image_index(coco: dict[str, Any]) -> dict[str, dict[str, Any]]:
    index: dict[str, dict[str, Any]] = {}
    for image in coco.get("images", []):
        file_name = str(image.get("file_name", ""))
        for key in {Path(file_name).name.casefold(), Path(file_name).stem.casefold()}:
            if key and key in index and index[key].get("id") != image.get("id"):
                raise ValueError(f"Ambiguous COCO image key: {key}")
            if key:
                index[key] = image
    return index


def _extract_image_patient_id(
    row: dict[str, str], config: SriLankaImportConfig
) -> str:
    patient_column = config.image_columns.patient_id
    if patient_column is not None:
        value = row[patient_column].strip()
    else:
        image_id = row[config.image_columns.image_id].strip()
        match = re.search(config.image_patient_id_regex or "", image_id)
        value = match.group("patient_id").strip() if match else ""
    if not value:
        raise ValueError("Could not derive a patient ID for an image")
    return value


def _validate_expected_counts(
    patient_rows: list[dict[str, str]],
    image_rows: list[dict[str, str]],
    coco: dict[str, Any],
    config: SriLankaImportConfig,
) -> None:
    expected = config.expected_counts
    if expected is None:
        return
    actual = {
        "patients": len(patient_rows),
        "images": len(image_rows),
        "coco_images": len(coco.get("images", [])),
    }
    for field, value in actual.items():
        if value != getattr(expected, field):
            raise ValueError(
                f"Unexpected {field} count: expected {getattr(expected, field)}, got {value}"
            )
    category_column = config.image_columns.category
    category_counts: dict[str, int] = {}
    for row in image_rows:
        category = row[category_column].strip()
        category_counts[category] = category_counts.get(category, 0) + 1
    if category_counts != expected.categories:
        raise ValueError(
            f"Unexpected category distribution: expected {expected.categories}, "
            f"got {category_counts}"
        )


def _empty_clinical_row(patient_id: str, target: int) -> dict[str, Any]:
    row: dict[str, Any] = {
        PATIENT_ID_COLUMN: patient_id,
        TARGET_COLUMN: target,
    }
    row.update({column: None for column in FEATURE_COLUMNS})
    row.update({column: None for column in NUMERIC_FEATURES})
    row.update({column: None for column in CATEGORICAL_FEATURES})
    row.update({column: None for column in BINARY_FEATURES})
    return row


def _write_csv(path: Path, rows: list[dict[str, Any]], columns: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def _write_json_lines(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, allow_nan=False) + "\n")


def _import_sri_lanka_dataset_into_version(
    source_dir: str | Path,
    output_root: str | Path,
    *,
    version: str,
    config: SriLankaImportConfig,
    pseudonym_key: str,
    acknowledge_license: bool,
    copy_images: bool = True,
) -> ImportResult:
    if not acknowledge_license:
        raise ValueError("Restricted dataset license must be explicitly acknowledged")
    if len(pseudonym_key) < 16:
        raise ValueError("Pseudonym key must contain at least 16 characters")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", version):
        raise ValueError("version must be a safe identifier with at most 64 characters")

    source = Path(source_dir).resolve()
    target = Path(output_root).resolve() / version
    if target.exists():
        raise FileExistsError(f"Dataset version already exists: {target}")

    patient_csv = source / config.files.patients
    image_csv = source / config.files.images
    annotation_json = source / config.files.annotations
    image_directory = source / config.files.image_directory
    for required_path in [patient_csv, image_csv, annotation_json, image_directory]:
        if not required_path.exists():
            raise FileNotFoundError(f"Required dataset path not found: {required_path}")

    patient_rows = _read_csv(patient_csv)
    image_rows = _read_csv(image_csv)
    _require_columns(
        patient_rows,
        list(config.patient_columns.model_dump().values()),
        patient_csv,
    )
    _require_columns(
        image_rows,
        list(config.image_columns.model_dump().values()),
        image_csv,
    )
    coco = json.loads(annotation_json.read_text(encoding="utf-8"))
    if not isinstance(coco, dict) or not isinstance(coco.get("images"), list):
        raise ValueError("Annotation file is not a valid COCO object")
    _validate_expected_counts(patient_rows, image_rows, coco, config)

    secret = pseudonym_key.encode()
    patient_records: dict[str, dict[str, Any]] = {}
    patient_columns = config.patient_columns
    for row in patient_rows:
        source_patient_id = row[patient_columns.patient_id].strip()
        if not source_patient_id:
            raise ValueError("Patient ID cannot be empty")
        if source_patient_id in patient_records:
            raise ValueError(f"Duplicate patient ID: {source_patient_id}")
        patient_records[source_patient_id] = {
            "pseudonymous_patient_id": _pseudonymous_uuid(
                secret, "patient", source_patient_id
            ),
            "age": _optional_integer(row[patient_columns.age], "age"),
            "sex": _mapped_value(row[patient_columns.sex], config.value_maps.sex, "sex"),
            "smoking_status": _mapped_value(
                row[patient_columns.smoking],
                config.value_maps.smoking_status,
                "smoking",
            ),
            "alcohol_use": _mapped_value(
                row[patient_columns.alcohol],
                config.value_maps.alcohol_use,
                "alcohol",
            ),
            "betel_quid_exposure": _mapped_value(
                row[patient_columns.betel_quid],
                config.value_maps.boolean,
                "betel_quid",
            )
            if patient_columns.betel_quid
            else None,
            "reported_image_count": _optional_integer(
                row[patient_columns.total_images], "total_images"
            )
            if patient_columns.total_images
            else None,
        }

    by_name, by_stem = _image_index(image_directory)
    coco_index = _coco_image_index(coco)
    coco_annotations_by_image: dict[Any, list[dict[str, Any]]] = {}
    for annotation in coco.get("annotations", []):
        coco_annotations_by_image.setdefault(annotation.get("image_id"), []).append(annotation)

    target.mkdir(parents=True)
    output_images = target / "images"
    if copy_images:
        output_images.mkdir()

    visual_manifest: list[dict[str, Any]] = []
    label_audit: list[dict[str, Any]] = []
    remapped_coco_images: list[dict[str, Any]] = []
    remapped_coco_annotations: list[dict[str, Any]] = []
    patient_targets: dict[str, list[int]] = {patient_id: [] for patient_id in patient_records}
    acceptable_count = 0
    seen_image_ids: set[str] = set()

    for sequence, row in enumerate(image_rows, start=1):
        image_id = row[config.image_columns.image_id].strip()
        if not image_id:
            raise ValueError("Image ID cannot be empty")
        if image_id in seen_image_ids:
            raise ValueError(f"Duplicate image ID: {image_id}")
        seen_image_ids.add(image_id)
        source_patient_id = _extract_image_patient_id(row, config)
        if source_patient_id not in patient_records:
            raise ValueError(f"Image references unknown patient: {source_patient_id}")
        patient = patient_records[source_patient_id]
        category = row[config.image_columns.category].strip()
        target_value = int(_mapped_value(category, config.value_maps.target, "category"))
        patient_targets[source_patient_id].append(target_value)

        requested_file = (
            row[config.image_columns.file_name].strip()
            if config.image_columns.file_name
            else image_id
        )
        source_image = _resolve_image(requested_file, by_name, by_stem)
        content = source_image.read_bytes()
        quality = assess_image_quality(content, MIME_BY_SUFFIX[source_image.suffix.casefold()])
        if quality.is_acceptable:
            acceptable_count += 1
        pseudonymous_image_id = _pseudonymous_uuid(secret, "image", image_id)
        output_name = f"{pseudonymous_image_id}{source_image.suffix.casefold()}"
        if copy_images:
            destination = output_images / output_name
            shutil.copyfile(source_image, destination)
            image_path = destination.relative_to(target).as_posix()
        else:
            image_path = source_image.relative_to(source).as_posix()

        coco_image = coco_index.get(Path(requested_file).name.casefold()) or coco_index.get(
            Path(requested_file).stem.casefold()
        )
        if coco_image is None and config.require_coco_match:
            raise ValueError(f"No COCO image record found for: {requested_file}")
        coco_image_id = sequence
        annotation_count = 0
        reported_annotation_count = (
            _optional_integer(
                row[config.image_columns.annotated_regions], "annotated_regions"
            )
            if config.image_columns.annotated_regions
            else None
        )
        if coco_image is not None:
            remapped_image = dict(coco_image)
            remapped_image["id"] = coco_image_id
            remapped_image["file_name"] = image_path
            remapped_coco_images.append(remapped_image)
            for annotation in coco_annotations_by_image.get(coco_image.get("id"), []):
                remapped_annotation = dict(annotation)
                remapped_annotation["id"] = len(remapped_coco_annotations) + 1
                remapped_annotation["image_id"] = coco_image_id
                remapped_coco_annotations.append(remapped_annotation)
                annotation_count += 1

        visual_manifest.append(
            {
                "image_id": pseudonymous_image_id,
                "pseudonymous_patient_id": patient["pseudonymous_patient_id"],
                "image_path": image_path,
                "sha256": sha256(content).hexdigest(),
                "source_category": category,
                "target": target_value,
                "coco_image_id": coco_image_id if coco_image is not None else None,
                "annotation_count": annotation_count,
                "reported_annotation_count": reported_annotation_count,
                "quality": quality.model_dump(mode="json"),
            }
        )
        label_audit.append(
            {
                "image_id": pseudonymous_image_id,
                "pseudonymous_patient_id": patient["pseudonymous_patient_id"],
                "source_category": category,
                "clinical_diagnosis": row[
                    config.image_columns.clinical_diagnosis
                ].strip(),
                "target": target_value,
                "label_source": "dataset_mixed_clinical_and_histopathology",
                "certainty_grade": None,
            }
        )

    clinical_rows: list[dict[str, Any]] = []
    patient_audit: list[dict[str, Any]] = []
    for source_patient_id, patient in patient_records.items():
        targets = patient_targets[source_patient_id]
        if not targets:
            raise ValueError(f"Patient has no images: {source_patient_id}")
        clinical = _empty_clinical_row(
            patient["pseudonymous_patient_id"], max(targets)
        )
        clinical.update(
            {
                "age": patient["age"],
                "sex": patient["sex"],
                "smoking_status": patient["smoking_status"],
                "alcohol_use": patient["alcohol_use"],
            }
        )
        clinical_rows.append(clinical)
        patient_audit.append(
            {
                "pseudonymous_patient_id": patient["pseudonymous_patient_id"],
                "betel_quid_exposure": patient["betel_quid_exposure"],
                "reported_image_count": patient["reported_image_count"],
                "imported_image_count": len(targets),
                "patient_target": max(targets),
                "target_aggregation": "maximum_priority_across_patient_images",
            }
        )

    clinical_columns = [PATIENT_ID_COLUMN, TARGET_COLUMN, *FEATURE_COLUMNS]
    _write_csv(target / "clinical_training.csv", clinical_rows, clinical_columns)
    _write_json_lines(target / "visual_manifest.jsonl", visual_manifest)
    _write_json_lines(target / "label_audit.jsonl", label_audit)
    _write_json_lines(target / "patient_audit.jsonl", patient_audit)
    remapped_coco = {
        "info": {
            "description": "Pseudonymized OralScan research import",
            "source_doi": config.source_doi,
            "version": version,
        },
        "licenses": coco.get("licenses", []),
        "categories": coco.get("categories", []),
        "images": remapped_coco_images,
        "annotations": remapped_coco_annotations,
    }
    (target / "annotations.coco.json").write_text(
        json.dumps(remapped_coco, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )

    class_distribution: dict[str, int] = {}
    for row in visual_manifest:
        category = row["source_category"]
        class_distribution[category] = class_distribution.get(category, 0) + 1
    manifest = {
        "dataset_name": config.dataset_name,
        "dataset_version": version,
        "source_doi": config.source_doi,
        "publication_doi": config.publication_doi,
        "license": config.license,
        "imported_at": datetime.now(timezone.utc).isoformat(),
        "patient_count": len(clinical_rows),
        "image_count": len(visual_manifest),
        "acceptable_image_count": acceptable_count,
        "class_distribution": class_distribution,
        "target_mapping": config.value_maps.target,
        "histopathology_confirmation_rates": config.histopathology_confirmation_rates,
        "expected_counts": config.expected_counts.model_dump()
        if config.expected_counts
        else None,
        "patient_target_aggregation": "maximum priority across patient images",
        "images_copied": copy_images,
        "pseudonymization": "HMAC-SHA256 to UUID; key not stored",
        "source_hashes": {
            config.files.patients: _file_sha256(patient_csv),
            config.files.images: _file_sha256(image_csv),
            config.files.annotations: _file_sha256(annotation_json),
        },
        "limitations": [
            "Single-country Sri Lankan cohort.",
            "Histopathology confirmation is not available for every category or row.",
            "Clinical diagnosis is stored only in label_audit.jsonl and is never a feature.",
            "Several OralScan clinical features are unavailable and remain missing.",
        ],
    }
    (target / "dataset_manifest.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False),
        encoding="utf-8",
    )

    return ImportResult(
        output_dir=target,
        patient_count=len(clinical_rows),
        image_count=len(visual_manifest),
        acceptable_image_count=acceptable_count,
    )


def import_sri_lanka_dataset(
    source_dir: str | Path,
    output_root: str | Path,
    *,
    version: str,
    config: SriLankaImportConfig,
    pseudonym_key: str,
    acknowledge_license: bool,
    copy_images: bool = True,
) -> ImportResult:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", version):
        raise ValueError("version must be a safe identifier with at most 64 characters")
    output = Path(output_root).resolve()
    final_target = output / version
    if final_target.exists():
        raise FileExistsError(f"Dataset version already exists: {final_target}")
    staging_version = f"staging-{uuid4().hex}"
    staging_target = output / staging_version
    try:
        result = _import_sri_lanka_dataset_into_version(
            source_dir,
            output,
            version=staging_version,
            config=config,
            pseudonym_key=pseudonym_key,
            acknowledge_license=acknowledge_license,
            copy_images=copy_images,
        )
        manifest_path = staging_target / "dataset_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        manifest["dataset_version"] = version
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )
        coco_path = staging_target / "annotations.coco.json"
        coco = json.loads(coco_path.read_text(encoding="utf-8"))
        coco["info"]["version"] = version
        coco_path.write_text(
            json.dumps(coco, indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )
        staging_target.rename(final_target)
        return ImportResult(
            output_dir=final_target,
            patient_count=result.patient_count,
            image_count=result.image_count,
            acceptable_image_count=result.acceptable_image_count,
        )
    except Exception:
        if staging_target.exists():
            shutil.rmtree(staging_target)
        raise
