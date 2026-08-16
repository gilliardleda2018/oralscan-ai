from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from enum import Enum
import base64
import hashlib
import hmac
import json
import os
from typing import Annotated, Any, Callable

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from jwt import InvalidTokenError

from app.core.config import settings


PASSWORD_HASH_ALGORITHM = "pbkdf2_sha256"
PASSWORD_HASH_ITERATIONS = 600_000
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/token")


class Role(str, Enum):
    COLLECTOR = "collector"
    SPECIALIST = "specialist"
    RESEARCHER = "researcher"
    ADMIN = "administrator"


@dataclass(frozen=True)
class AuthenticatedUser:
    username: str
    role: Role


def hash_password(password: str, *, salt: bytes | None = None) -> str:
    if len(password) < 12:
        raise ValueError("Password must contain at least 12 characters.")
    actual_salt = salt or os.urandom(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), actual_salt, PASSWORD_HASH_ITERATIONS
    )
    return "$".join(
        (
            PASSWORD_HASH_ALGORITHM,
            str(PASSWORD_HASH_ITERATIONS),
            base64.urlsafe_b64encode(actual_salt).decode("ascii"),
            base64.urlsafe_b64encode(digest).decode("ascii"),
        )
    )


def verify_password(password: str, encoded_hash: str) -> bool:
    try:
        algorithm, iterations_text, salt_text, digest_text = encoded_hash.split("$")
        if algorithm != PASSWORD_HASH_ALGORITHM:
            return False
        iterations = int(iterations_text)
        if iterations < 100_000:
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected = base64.urlsafe_b64decode(digest_text.encode("ascii"))
    except (ValueError, TypeError):
        return False
    actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual, expected)


def _configured_users() -> dict[str, dict[str, str]]:
    try:
        raw: Any = json.loads(settings.auth_users_json)
    except json.JSONDecodeError as exc:
        raise RuntimeError("AUTH_USERS_JSON is not valid JSON.") from exc
    if not isinstance(raw, dict):
        raise RuntimeError("AUTH_USERS_JSON must be a JSON object.")
    users: dict[str, dict[str, str]] = {}
    for username, record in raw.items():
        if not isinstance(username, str) or not isinstance(record, dict):
            raise RuntimeError("AUTH_USERS_JSON contains an invalid user record.")
        password_hash = record.get("password_hash")
        role = record.get("role")
        if not isinstance(password_hash, str) or not isinstance(role, str):
            raise RuntimeError("Each auth user needs password_hash and role strings.")
        Role(role)
        users[username] = {"password_hash": password_hash, "role": role}
    return users


def security_configuration_errors() -> list[str]:
    errors: list[str] = []
    if len(settings.jwt_secret) < 32:
        errors.append("JWT_SECRET")
    if len(settings.storage_signing_secret or settings.jwt_secret) < 32:
        errors.append("STORAGE_SIGNING_SECRET")
    if settings.jwt_access_token_minutes < 1:
        errors.append("JWT_ACCESS_TOKEN_MINUTES")
    if not 1 <= settings.signed_url_ttl_seconds <= 3600:
        errors.append("SIGNED_URL_TTL_SECONDS")
    try:
        users = _configured_users()
        if not users:
            errors.append("AUTH_USERS_JSON")
    except (RuntimeError, ValueError):
        errors.append("AUTH_USERS_JSON")
    return errors


def authenticate_user(username: str, password: str) -> AuthenticatedUser | None:
    record = _configured_users().get(username)
    if record is None or not verify_password(password, record["password_hash"]):
        return None
    return AuthenticatedUser(username=username, role=Role(record["role"]))


def _validated_jwt_secret() -> str:
    if len(settings.jwt_secret) < 32:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Autenticação não configurada.",
        )
    return settings.jwt_secret


def create_access_token(user: AuthenticatedUser, now: datetime | None = None) -> str:
    issued_at = now or datetime.now(timezone.utc)
    expires_at = issued_at + timedelta(minutes=settings.jwt_access_token_minutes)
    payload = {
        "sub": user.username,
        "role": user.role.value,
        "iss": settings.jwt_issuer,
        "aud": settings.jwt_audience,
        "iat": issued_at,
        "exp": expires_at,
    }
    return jwt.encode(payload, _validated_jwt_secret(), algorithm="HS256")


def current_user(token: Annotated[str, Depends(oauth2_scheme)]) -> AuthenticatedUser:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Credenciais inválidas ou expiradas.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(
            token,
            _validated_jwt_secret(),
            algorithms=["HS256"],
            audience=settings.jwt_audience,
            issuer=settings.jwt_issuer,
            options={"require": ["sub", "role", "iss", "aud", "iat", "exp"]},
        )
        username = payload["sub"]
        role = Role(payload["role"])
        if not isinstance(username, str) or not username:
            raise ValueError
    except (InvalidTokenError, KeyError, TypeError, ValueError):
        raise unauthorized
    return AuthenticatedUser(username=username, role=role)


def require_roles(*allowed_roles: Role) -> Callable[..., AuthenticatedUser]:
    allowed = set(allowed_roles)

    def dependency(
        user: Annotated[AuthenticatedUser, Depends(current_user)],
    ) -> AuthenticatedUser:
        if user.role != Role.ADMIN and user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Permissão insuficiente para esta operação.",
            )
        return user

    return dependency
