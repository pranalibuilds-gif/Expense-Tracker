import secrets
from datetime import UTC, datetime, timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings

password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, hashed_password: str) -> bool:
    return password_hash.verify(password, hashed_password)


def create_access_token(user_id: str, token_version: int) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": user_id,
            "type": "access",
            "ver": token_version,
            "iat": now,
            "exp": now + timedelta(minutes=settings.access_token_minutes),
        },
        settings.jwt_secret_key,
        algorithm="HS256",
    )


def create_refresh_token(user_id: str, token_version: int) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    return jwt.encode(
        {
            "sub": user_id,
            "type": "refresh",
            "ver": token_version,
            "iat": now,
            "exp": now + timedelta(days=settings.refresh_token_days),
        },
        settings.jwt_secret_key,
        algorithm="HS256",
    )


def decode_token(token: str) -> dict:
    return jwt.decode(
        token,
        get_settings().jwt_secret_key,
        algorithms=["HS256"],
        options={"require": ["sub", "type", "ver", "exp", "iat"]},
    )


def create_csrf_token() -> str:
    return secrets.token_urlsafe(32)
