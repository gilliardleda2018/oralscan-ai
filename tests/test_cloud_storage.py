from uuid import uuid4

import pytest

from app.services.private_storage import GCSImageStorage


class NotFound(Exception):
    pass


class FakeBlob:
    def __init__(self, objects: dict[str, bytes], key: str) -> None:
        self.objects = objects
        self.key = key

    def upload_from_string(self, content: bytes, if_generation_match: int) -> None:
        assert if_generation_match == 0
        if self.key in self.objects:
            raise RuntimeError("object already exists")
        self.objects[self.key] = content

    def download_as_bytes(self) -> bytes:
        if self.key not in self.objects:
            raise NotFound
        return self.objects[self.key]

    def delete(self) -> None:
        if self.key not in self.objects:
            raise NotFound
        del self.objects[self.key]


class FakeBucket:
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}

    def blob(self, key: str) -> FakeBlob:
        return FakeBlob(self.objects, key)


class FakeClient:
    def __init__(self) -> None:
        self.fake_bucket = FakeBucket()

    def bucket(self, _name: str) -> FakeBucket:
        return self.fake_bucket


def test_gcs_storage_round_trip_and_signed_access() -> None:
    storage = GCSImageStorage("oralscan-private-test", client=FakeClient())
    case_id = uuid4()
    image_id = uuid4()
    uri = storage.save(case_id, image_id, b"private-image")

    assert uri == f"gs://oralscan-private-test/cases/{case_id}/images/{image_id}"
    assert storage.read(uri) == b"private-image"
    assert storage.owns(uri)

    token = storage.create_signed_token(uri, image_id)
    assert storage.verify_signed_token(token) == (image_id, uri)

    storage.delete(uri)
    with pytest.raises(FileNotFoundError):
        storage.read(uri)


def test_gcs_storage_rejects_foreign_or_traversal_uris() -> None:
    storage = GCSImageStorage("oralscan-private-test", client=FakeClient())
    assert not storage.owns("gs://another-bucket/cases/a/images/b")
    assert not storage.owns("gs://oralscan-private-test/cases/../images/file")
