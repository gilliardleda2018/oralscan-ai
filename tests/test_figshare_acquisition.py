from pathlib import Path

import pytest

from app.datasets.figshare import (
    _file_md5,
    _safe_filename,
    acquire_figshare_archive,
    select_figshare_file,
)


def test_safe_filename_rejects_paths() -> None:
    assert _safe_filename("SMART-OM.zip") == "SMART-OM.zip"
    with pytest.raises(ValueError, match="Unsafe"):
        _safe_filename("../SMART-OM.zip")


def test_select_figshare_file_validates_metadata() -> None:
    metadata = {
        "files": [
            {
                "id": 10,
                "name": "SMART-OM.zip",
                "download_url": "https://ndownloader.figshare.com/files/123",
                "size": 100,
                "supplied_md5": "27db67d29be86f4f18ec155b4f0159fe",
            }
        ]
    }

    selected = select_figshare_file(metadata, "SMART-OM.zip")

    assert selected.file_id == 10
    assert selected.size == 100


def test_file_md5_is_reproducible(tmp_path: Path) -> None:
    content = tmp_path / "archive.zip"
    content.write_bytes(b"oralscan")

    assert _file_md5(content) == "da120ea502853504a78ed1629129a744"


def test_acquisition_requires_license_acknowledgement(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="explicitly acknowledged"):
        acquire_figshare_archive(
            article_id=31341790,
            filename="SMART-OM.zip",
            destination_root=tmp_path,
            dataset_id="smart-om",
            catalog_version="test",
            expected_license="CC BY 4.0",
            acknowledge_license=False,
        )
