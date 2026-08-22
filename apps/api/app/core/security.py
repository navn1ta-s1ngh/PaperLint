"""JWT access/refresh primitives and password hashing (spec §11: "Auth ...
self-implemented for depth" -- no Clerk, no Auth0).

This module only knows how to encode/decode/verify tokens and hash/verify
passwords -- it never touches the database. Refresh-token *persistence*
(rotation, family revocation, reuse detection) lives in
``app.services.auth``, which is the module that actually needs a
``Session``.

Two separate signing secrets (``jwt_secret``/``jwt_refresh_secret``) so a
leaked access-token secret can't be used to forge a refresh token or vice
versa.

Password hashing calls the ``bcrypt`` library directly rather than going
through ``passlib``'s ``CryptContext``: passlib 1.7.4 (last released
2020) probes the installed ``bcrypt`` module for an ``__about__``
attribute that bcrypt itself dropped in 4.x, which makes passlib's own
internal self-test raise before it ever hashes anything -- a known
passlib/bcrypt compatibility break, not a bug in this code. Calling
``bcrypt.hashpw``/``checkpw`` directly sidesteps it entirely and is one
fewer dependency doing the same one job.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt
from jose import JWTError, jwt

from app.core.config import get_settings

ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))


def create_access_token(user_id: uuid.UUID) -> str:
    settings = get_settings()
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_access_ttl_minutes)
    payload = {"sub": str(user_id), "type": "access", "exp": expires_at}
    return jwt.encode(payload, settings.jwt_secret, algorithm=ALGORITHM)


def create_refresh_token(
    *, user_id: uuid.UUID, token_id: uuid.UUID, family_id: uuid.UUID, expires_at: datetime
) -> str:
    settings = get_settings()
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "jti": str(token_id),
        "family": str(family_id),
        "exp": expires_at,
    }
    return jwt.encode(payload, settings.jwt_refresh_secret, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict[str, Any]:
    """Raises ``ValueError`` for any invalid/expired/wrong-type token --
    callers never need to know about ``jose``'s own exception hierarchy."""

    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[ALGORITHM])
    except JWTError as exc:
        raise ValueError("invalid or expired access token") from exc
    if payload.get("type") != "access":
        raise ValueError("not an access token")
    return payload


def decode_refresh_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.jwt_refresh_secret, algorithms=[ALGORITHM])
    except JWTError as exc:
        raise ValueError("invalid or expired refresh token") from exc
    if payload.get("type") != "refresh":
        raise ValueError("not a refresh token")
    return payload
