from __future__ import annotations

from dataclasses import dataclass
from hashlib import md5
import json
from pathlib import Path
import re
from typing import Any
from urllib.parse import urlparse
from urllib.request import Request, urlopen


FIGSHARE_API = "https://api.figshare.com/v2/articles/{article_id}"


@dataclass(frozen=True)
class FigshareFile:
    file_id: int
    name: str
    download_url: str
    size: int
    supplied_md5: str


@dataclass(frozen=True)
class AcquisitionResult:
    dataset_dir: Path
    archive_path: Path
    receipt_path: Path
    downloaded_bytes: int
    md5: str


def _safe_filename(value: str) -> str:
    name = Path(value).name
    if name != value or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,254}", name):
        raise ValueError(f"Unsafe Figshare filename: {value!r}")
    return name


def _file_md5(path: Path) -> str:
    digest = md5(usedforsecurity=False)
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def fetch_figshare_metadata(article_id: int) -> dict[str, Any]:
    if article_id <= 0:
        raise ValueError("article_id must be positive")
    request = Request(
        FIGSHARE_API.format(article_id=article_id),
        headers={"User-Agent": "OralScan-AI-research-dataset-auditor/0.10"},
    )
    with urlopen(request, timeout=30) as response:  # noqa: S310 - fixed HTTPS host
        payload = json.load(response)
    if not isinstance(payload, dict) or payload.get("id") != article_id:
        raise ValueError("Unexpected Figshare metadata response")
    return payload


def select_figshare_file(metadata: dict[str, Any], filename: str) -> FigshareFile:
    selected_name = _safe_filename(filename)
    matches = [item for item in metadata.get("files", []) if item.get("name") == selected_name]
    if len(matches) != 1:
        raise ValueError(f"Expected exactly one Figshare file named {selected_name}")
    item = matches[0]
    download_url = str(item.get("download_url", ""))
    parsed = urlparse(download_url)
    if parsed.scheme != "https" or not parsed.hostname:
        raise ValueError("Figshare download URL must use HTTPS")
    size = int(item.get("size", 0))
    supplied_md5 = str(item.get("supplied_md5", "")).lower()
    if size <= 0 or not re.fullmatch(r"[0-9a-f]{32}", supplied_md5):
        raise ValueError("Figshare file is missing size or MD5 metadata")
    return FigshareFile(
        file_id=int(item["id"]),
        name=selected_name,
        download_url=download_url,
        size=size,
        supplied_md5=supplied_md5,
    )


def acquire_figshare_archive(
    *,
    article_id: int,
    filename: str,
    destination_root: str | Path,
    dataset_id: str,
    catalog_version: str,
    expected_license: str,
    acknowledge_license: bool,
) -> AcquisitionResult:
    if not acknowledge_license:
        raise ValueError("Dataset license must be explicitly acknowledged")
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{1,63}", dataset_id):
        raise ValueError("dataset_id must be a safe identifier")

    metadata = fetch_figshare_metadata(article_id)
    license_name = str((metadata.get("license") or {}).get("name", ""))
    if license_name != expected_license:
        raise ValueError(
            f"Figshare license changed: expected {expected_license!r}, got {license_name!r}"
        )
    selected = select_figshare_file(metadata, filename)
    version = int(metadata.get("version", 0))
    if version <= 0:
        raise ValueError("Figshare metadata has no valid version")

    dataset_dir = Path(destination_root).resolve() / dataset_id / f"figshare-v{version}"
    dataset_dir.mkdir(parents=True, exist_ok=True)
    archive_path = dataset_dir / selected.name
    partial_path = dataset_dir / f"{selected.name}.part"
    receipt_path = dataset_dir / "acquisition_receipt.json"

    if archive_path.exists():
        actual_md5 = _file_md5(archive_path)
        if archive_path.stat().st_size != selected.size or actual_md5 != selected.supplied_md5:
            raise ValueError("Existing archive does not match the official size and MD5")
    else:
        offset = partial_path.stat().st_size if partial_path.exists() else 0
        if offset > selected.size:
            raise ValueError("Partial download is larger than the official file")
        headers = {"User-Agent": "OralScan-AI-research-dataset-auditor/0.10"}
        if offset:
            headers["Range"] = f"bytes={offset}-"
        request = Request(selected.download_url, headers=headers)
        with urlopen(request, timeout=60) as response:  # noqa: S310 - URL validated above
            append = offset > 0 and getattr(response, "status", None) == 206
            mode = "ab" if append else "wb"
            with partial_path.open(mode) as output:
                while chunk := response.read(4 * 1024 * 1024):
                    output.write(chunk)
        if partial_path.stat().st_size != selected.size:
            raise ValueError("Downloaded file size does not match Figshare metadata")
        actual_md5 = _file_md5(partial_path)
        if actual_md5 != selected.supplied_md5:
            raise ValueError("Downloaded file MD5 does not match Figshare metadata")
        partial_path.replace(archive_path)

    receipt = {
        "dataset_id": dataset_id,
        "catalog_version": catalog_version,
        "figshare_article_id": article_id,
        "figshare_version": version,
        "doi": metadata.get("doi"),
        "license": license_name,
        "license_url": (metadata.get("license") or {}).get("url"),
        "file_id": selected.file_id,
        "filename": selected.name,
        "bytes": selected.size,
        "md5": selected.supplied_md5,
    }
    receipt_path.write_text(
        json.dumps(receipt, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return AcquisitionResult(
        dataset_dir=dataset_dir,
        archive_path=archive_path,
        receipt_path=receipt_path,
        downloaded_bytes=selected.size,
        md5=selected.supplied_md5,
    )
