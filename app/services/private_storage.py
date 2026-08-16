from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path, PurePosixPath
import os
from typing import Any, Protocol
from uuid import UUID, uuid4

import jwt
from fastapi import HTTPException, status
from jwt import InvalidTokenError

from app.core.config import settings


class ImageStorage(Protocol):
    def save(self, case_id: UUID, image_id: UUID, content: bytes) -> str: ...
    def delete(self, private_uri: str) -> None: ...
    def read(self, private_uri: str) -> bytes: ...
    def owns(self, private_uri: str) -> bool: ...
    def create_signed_token(self, private_uri: str, image_id: UUID) -> str: ...
    def verify_signed_token(self, token: str) -> tuple[UUID, str]: ...


class SignedImageStorage:
    def create_signed_token(self, private_uri: str, image_id: UUID) -> str:
        if not self.owns(private_uri):
            raise ValueError("Private URI does not belong to this storage backend.")
        now = datetime.now(timezone.utc)
        return jwt.encode(
            {
                "sub": str(image_id),
                "uri": private_uri,
                "aud": "oralscan-private-image",
                "iat": now,
                "exp": now + timedelta(seconds=settings.signed_url_ttl_seconds),
            },
            self._signing_secret(),
            algorithm="HS256",
        )

    def verify_signed_token(self, token: str) -> tuple[UUID, str]:
        try:
            payload = jwt.decode(
                token,
                self._signing_secret(),
                algorithms=["HS256"],
                audience="oralscan-private-image",
                options={"require": ["sub", "uri", "aud", "iat", "exp"]},
            )
            image_id = UUID(payload["sub"])
            private_uri = payload["uri"]
            if not isinstance(private_uri, str) or not self.owns(private_uri):
                raise ValueError
        except (InvalidTokenError, KeyError, TypeError, ValueError):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="URL assinada inválida ou expirada.",
            )
        return image_id, private_uri

    @staticmethod
    def _signing_secret() -> str:
        secret = settings.storage_signing_secret or settings.jwt_secret
        if len(secret) < 32:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Assinatura de armazenamento não configurada.",
            )
        return secret


class PrivateImageStorage(SignedImageStorage):
    def __init__(self, root: Path | None = None) -> None:
        self.root = (root or Path(settings.private_storage_root)).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def save(self, case_id: UUID, image_id: UUID, content: bytes) -> str:
        key = PurePosixPath("cases", str(case_id), "images", str(image_id))
        target = self._path_for_key(key)
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(f".{target.name}.{uuid4().hex}.tmp")
        try:
            with temporary.open("xb") as stream:
                stream.write(content)
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)
        return f"{settings.image_storage_base_uri}/{key.as_posix()}"

    def delete(self, private_uri: str) -> None:
        self.resolve(private_uri).unlink(missing_ok=True)

    def read(self, private_uri: str) -> bytes:
        try:
            return self.resolve(private_uri).read_bytes()
        except FileNotFoundError:
            raise
        except OSError as exc:
            raise OSError("Unable to read private image.") from exc

    def owns(self, private_uri: str) -> bool:
        try:
            self.resolve(private_uri)
        except ValueError:
            return False
        return True

    def resolve(self, private_uri: str) -> Path:
        prefix = f"{settings.image_storage_base_uri}/"
        if not private_uri.startswith(prefix):
            raise ValueError("Private URI does not belong to this storage backend.")
        key = PurePosixPath(private_uri.removeprefix(prefix))
        if key.is_absolute() or ".." in key.parts:
            raise ValueError("Invalid private storage key.")
        return self._path_for_key(key)

    def _path_for_key(self, key: PurePosixPath) -> Path:
        path = self.root.joinpath(*key.parts).resolve()
        if path != self.root and self.root not in path.parents:
            raise ValueError("Storage path escaped the private root.")
        return path


class GCSImageStorage(SignedImageStorage):
    def __init__(self, bucket_name: str, client: Any | None = None) -> None:
        if not bucket_name or "/" in bucket_name:
            raise ValueError("GCS_BUCKET_NAME must contain a valid bucket name.")
        if client is None:
            from google.cloud import storage

            client = storage.Client()
        self.bucket_name = bucket_name
        self.bucket = client.bucket(bucket_name)

    def save(self, case_id: UUID, image_id: UUID, content: bytes) -> str:
        key = self._key(case_id, image_id)
        try:
            self.bucket.blob(key).upload_from_string(content, if_generation_match=0)
        except Exception as exc:
            raise OSError("Unable to persist image in Cloud Storage.") from exc
        return f"gs://{self.bucket_name}/{key}"

    def delete(self, private_uri: str) -> None:
        key = self._key_from_uri(private_uri)
        try:
            self.bucket.blob(key).delete()
        except Exception as exc:
            if exc.__class__.__name__ != "NotFound":
                raise OSError("Unable to delete image from Cloud Storage.") from exc

    def read(self, private_uri: str) -> bytes:
        key = self._key_from_uri(private_uri)
        try:
            return self.bucket.blob(key).download_as_bytes()
        except Exception as exc:
            if exc.__class__.__name__ == "NotFound":
                raise FileNotFoundError(private_uri) from exc
            raise OSError("Unable to read image from Cloud Storage.") from exc

    def owns(self, private_uri: str) -> bool:
        try:
            self._key_from_uri(private_uri)
        except ValueError:
            return False
        return True

    @staticmethod
    def _key(case_id: UUID, image_id: UUID) -> str:
        return PurePosixPath("cases", str(case_id), "images", str(image_id)).as_posix()

    def _key_from_uri(self, private_uri: str) -> str:
        prefix = f"gs://{self.bucket_name}/"
        if not private_uri.startswith(prefix):
            raise ValueError("Cloud Storage URI belongs to another bucket.")
        key = PurePosixPath(private_uri.removeprefix(prefix))
        if key.is_absolute() or ".." in key.parts or len(key.parts) != 4:
            raise ValueError("Invalid Cloud Storage object key.")
        if key.parts[0] != "cases" or key.parts[2] != "images":
            raise ValueError("Invalid Cloud Storage object key.")
        UUID(key.parts[1])
        UUID(key.parts[3])
        return key.as_posix()


def create_image_storage() -> ImageStorage:
    if settings.image_storage_backend == "local":
        return PrivateImageStorage()
    if settings.image_storage_backend == "gcs":
        return GCSImageStorage(settings.gcs_bucket_name)
    raise RuntimeError("IMAGE_STORAGE_BACKEND must be 'local' or 'gcs'.")


private_image_storage = create_image_storage()
