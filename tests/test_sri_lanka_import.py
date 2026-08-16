import csv
import json
from pathlib import Path

import pandas as pd
import pytest

from app.datasets.sri_lanka import (
    SriLankaImportConfig,
    import_sri_lanka_dataset,
    inspect_dataset_layout,
    load_import_config,
)
from app.ml.clinical_features import validate_training_frame
from tests.test_triage import make_image


PROJECT_ROOT = Path(__file__).parents[1]
CONFIG_PATH = PROJECT_ROOT / "config" / "sri_lanka_dataset.example.json"


def import_config_for_test() -> SriLankaImportConfig:
    return load_import_config(CONFIG_PATH).model_copy(update={"expected_counts": None})


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def create_source_dataset(root: Path) -> Path:
    source = root / "source"
    images = source / "Images"
    images.mkdir(parents=True)
    write_csv(
        source / "Patientwise_data.csv",
        [
            {
                "Patient_ID": "P1",
                "Age": "40",
                "Sex": "Female",
                "Smoking": "No",
                "Alcohol": "No",
                "Betel_Quid": "No",
                "Image_Count": "1",
            },
            {
                "Patient_ID": "P2",
                "Age": "65",
                "Sex": "Male",
                "Smoking": "Yes",
                "Alcohol": "Yes",
                "Betel_Quid": "Yes",
                "Image_Count": "1",
            },
        ],
    )
    write_csv(
        source / "Imagewise_data.csv",
        [
            {
                "Image_ID": "P1_1.jpg",
                "Category": "Healthy",
                "Clinical_Diagnosis": "normal mucosa",
                "Annotated_Regions": "1",
            },
            {
                "Image_ID": "P2_1.jpg",
                "Category": "OCA",
                "Clinical_Diagnosis": "squamous cell carcinoma",
                "Annotated_Regions": "1",
            },
        ],
    )
    (images / "P1_1.jpg").write_bytes(make_image())
    (images / "P2_1.jpg").write_bytes(make_image())
    coco = {
        "images": [
            {"id": 10, "file_name": "P1_1.jpg", "width": 800, "height": 600},
            {"id": 20, "file_name": "P2_1.jpg", "width": 800, "height": 600},
        ],
        "annotations": [
            {"id": 100, "image_id": 10, "category_id": 1, "bbox": [0, 0, 10, 10]},
            {"id": 200, "image_id": 20, "category_id": 2, "bbox": [1, 1, 20, 20]},
        ],
        "categories": [
            {"id": 1, "name": "oral_cavity"},
            {"id": 2, "name": "lesion"},
        ],
    }
    (source / "Annotation.json").write_text(json.dumps(coco), encoding="utf-8")
    return source


def test_inspects_layout_without_exposing_row_values(tmp_path: Path) -> None:
    source = create_source_dataset(tmp_path)

    inspection = inspect_dataset_layout(source)

    assert inspection["patient_csv"]["rows"] == 2
    assert inspection["image_csv"]["rows"] == 2
    assert inspection["coco"]["images"] == 2
    assert inspection["coco"]["annotations"] == 2
    assert inspection["image_directory"]["files"] == 2
    assert "P1" not in json.dumps(inspection)


def test_imports_pseudonymized_multimodal_dataset(tmp_path: Path) -> None:
    source = create_source_dataset(tmp_path)
    result = import_sri_lanka_dataset(
        source,
        tmp_path / "processed",
        version="test-v1",
        config=import_config_for_test(),
        pseudonym_key="test-secret-with-adequate-length",
        acknowledge_license=True,
    )

    assert result.patient_count == 2
    assert result.image_count == 2
    assert result.acceptable_image_count == 2
    assert len(list((result.output_dir / "images").glob("*.jpg"))) == 2

    clinical = pd.read_csv(result.output_dir / "clinical_training.csv")
    validate_training_frame(clinical)
    assert sorted(clinical["target"].tolist()) == [0, 1]
    assert sorted(clinical["age"].tolist()) == [40, 65]
    assert "clinical_diagnosis" not in clinical.columns

    visual_rows = [
        json.loads(line)
        for line in (result.output_dir / "visual_manifest.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
    ]
    assert all(row["quality"]["is_acceptable"] for row in visual_rows)
    assert all(row["image_path"].startswith("images/") for row in visual_rows)
    assert all(len(row["sha256"]) == 64 for row in visual_rows)

    labels = (result.output_dir / "label_audit.jsonl").read_text(encoding="utf-8")
    assert "squamous cell carcinoma" in labels
    assert "squamous cell carcinoma" not in (
        result.output_dir / "clinical_training.csv"
    ).read_text(encoding="utf-8")

    remapped_coco = json.loads(
        (result.output_dir / "annotations.coco.json").read_text(encoding="utf-8")
    )
    assert {image["id"] for image in remapped_coco["images"]} == {1, 2}
    assert all(image["file_name"].startswith("images/") for image in remapped_coco["images"])
    assert {annotation["image_id"] for annotation in remapped_coco["annotations"]} == {1, 2}

    manifest = json.loads(
        (result.output_dir / "dataset_manifest.json").read_text(encoding="utf-8")
    )
    assert manifest["source_doi"] == "10.5281/zenodo.10664056"
    assert manifest["patient_count"] == 2
    assert manifest["image_count"] == 2
    assert set(manifest["source_hashes"]) == {
        "Patientwise_data.csv",
        "Imagewise_data.csv",
        "Annotation.json",
    }

    textual_outputs = "\n".join(
        path.read_text(encoding="utf-8")
        for path in result.output_dir.iterdir()
        if path.is_file()
    )
    assert "P1_1" not in textual_outputs
    assert "P2_1" not in textual_outputs


def test_requires_license_acknowledgement_and_secret(tmp_path: Path) -> None:
    source = create_source_dataset(tmp_path)
    config = import_config_for_test()

    with pytest.raises(ValueError, match="license"):
        import_sri_lanka_dataset(
            source,
            tmp_path / "processed",
            version="test-v1",
            config=config,
            pseudonym_key="test-secret-with-adequate-length",
            acknowledge_license=False,
        )

    with pytest.raises(ValueError, match="at least 16"):
        import_sri_lanka_dataset(
            source,
            tmp_path / "processed",
            version="test-v1",
            config=config,
            pseudonym_key="short",
            acknowledge_license=True,
        )


def test_refuses_to_overwrite_dataset_version(tmp_path: Path) -> None:
    source = create_source_dataset(tmp_path)
    output = tmp_path / "processed"
    config = import_config_for_test()
    arguments = {
        "version": "test-v1",
        "config": config,
        "pseudonym_key": "test-secret-with-adequate-length",
        "acknowledge_license": True,
    }
    import_sri_lanka_dataset(source, output, **arguments)

    with pytest.raises(FileExistsError, match="already exists"):
        import_sri_lanka_dataset(source, output, **arguments)


def test_failed_import_removes_staging_version(tmp_path: Path) -> None:
    source = create_source_dataset(tmp_path)
    image_csv = source / "Imagewise_data.csv"
    content = image_csv.read_text(encoding="utf-8").replace("Healthy", "Unknown")
    image_csv.write_text(content, encoding="utf-8")
    output = tmp_path / "processed"

    with pytest.raises(ValueError, match="Unmapped value"):
        import_sri_lanka_dataset(
            source,
            output,
            version="test-v1",
            config=import_config_for_test(),
            pseudonym_key="test-secret-with-adequate-length",
            acknowledge_license=True,
        )

    assert not (output / "test-v1").exists()
    assert not list(output.glob("staging-*"))


def test_rejects_unsafe_version_path(tmp_path: Path) -> None:
    source = create_source_dataset(tmp_path)

    with pytest.raises(ValueError, match="safe identifier"):
        import_sri_lanka_dataset(
            source,
            tmp_path / "processed",
            version="../outside",
            config=import_config_for_test(),
            pseudonym_key="test-secret-with-adequate-length",
            acknowledge_license=True,
        )


def test_rejects_incomplete_dataset_against_published_counts(tmp_path: Path) -> None:
    source = create_source_dataset(tmp_path)

    with pytest.raises(ValueError, match="Unexpected patients count"):
        import_sri_lanka_dataset(
            source,
            tmp_path / "processed",
            version="test-v1",
            config=load_import_config(CONFIG_PATH),
            pseudonym_key="test-secret-with-adequate-length",
            acknowledge_license=True,
        )
