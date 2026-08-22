"""Refresh-token persistence: issuance, rotation, family revocation, reuse
detection (spec §11). ``app.core.security`` only knows how to
encode/decode/verify JWTs; this module is the one that touches the
database, since rotation-with-reuse-detection needs server-side state a
stateless JWT can't carry (see ``app.models.refresh_token``).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import Response
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import get_settings
from app.core.errors import refresh_reuse_detected, unauthenticated
from app.models.refresh_token import RefreshToken
from app.models.user import User


def _as_utc(dt: datetime) -> datetime:
    """SQLite (this worktree's test-only stand-in for Postgres -- see
    ``app.core.db``) drops tzinfo on read even for a ``DateTime(timezone=
    True)`` column; Postgres itself preserves it. Every datetime this
    module writes is already UTC, so a naive value read back is always
    safe to treat as UTC rather than the local zone.
    """

    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def issue_token_pair(
    db: Session, user: User, *, family_id: uuid.UUID | None = None
) -> tuple[str, str]:
    """Creates a new ``RefreshToken`` row (flushed, not committed -- the
    caller controls the transaction boundary) and returns
    ``(access_token, refresh_token)`` as encoded JWTs."""

    settings = get_settings()
    now = datetime.now(timezone.utc)
    token_id = uuid.uuid4()
    family = family_id or uuid.uuid4()
    expires_at = now + timedelta(days=settings.jwt_refresh_ttl_days)

    db.add(
        RefreshToken(
            id=token_id,
            user_id=user.id,
            family_id=family,
            created_at=now,
            expires_at=expires_at,
        )
    )
    db.flush()

    access_token = security.create_access_token(user.id)
    refresh_token = security.create_refresh_token(
        user_id=user.id, token_id=token_id, family_id=family, expires_at=expires_at
    )
    return access_token, refresh_token


def rotate_refresh_token(db: Session, raw_token: str) -> tuple[User, str, str]:
    """Verifies + rotates a refresh token. Raises ``UNAUTHENTICATED`` for
    any garden-variety invalid/expired token, and
    ``REFRESH_REUSE_DETECTED`` -- after revoking the whole token family --
    if the presented token was already rotated once before (spec:
    ``docs/API_CONTRACT.md``'s ``REFRESH_REUSE_DETECTED``).
    """

    try:
        payload = security.decode_refresh_token(raw_token)
    except ValueError:
        raise unauthenticated("invalid refresh token") from None

    try:
        token_id = uuid.UUID(payload["jti"])
        family_id = uuid.UUID(payload["family"])
    except (KeyError, ValueError):
        raise unauthenticated("invalid refresh token") from None

    row = db.get(RefreshToken, token_id)
    if row is None:
        raise unauthenticated("invalid refresh token")

    now = datetime.now(timezone.utc)

    if row.revoked_at is not None:
        # Replay of an already-rotated token: the strongest signal we get
        # that this refresh token leaked. Revoke every still-live token in
        # the family, not just the replayed one.
        db.query(RefreshToken).filter(
            RefreshToken.family_id == family_id,
            RefreshToken.revoked_at.is_(None),
        ).update({"revoked_at": now})
        db.commit()
        raise refresh_reuse_detected()

    if _as_utc(row.expires_at) < now:
        raise unauthenticated("refresh token expired")

    user = db.get(User, row.user_id)
    if user is None:
        raise unauthenticated("invalid refresh token")

    row.revoked_at = now
    access_token, refresh_token = issue_token_pair(db, user, family_id=family_id)
    db.commit()
    return user, access_token, refresh_token


def revoke_refresh_token(db: Session, raw_token: str) -> None:
    """Logout: revokes only the presented token, not its whole family --
    logging out is not a compromise signal."""

    try:
        payload = security.decode_refresh_token(raw_token)
        token_id = uuid.UUID(payload["jti"])
    except (ValueError, KeyError):
        return

    row = db.get(RefreshToken, token_id)
    if row is not None and row.revoked_at is None:
        row.revoked_at = datetime.now(timezone.utc)
        db.commit()


def set_auth_cookies(response: Response, access_token: str, refresh_token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        settings.access_cookie_name,
        access_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.jwt_access_ttl_minutes * 60,
        path="/",
    )
    response.set_cookie(
        settings.refresh_cookie_name,
        refresh_token,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="lax",
        max_age=settings.jwt_refresh_ttl_days * 86400,
        path=settings.refresh_cookie_path,
    )


def clear_auth_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(settings.access_cookie_name, path="/")
    response.delete_cookie(settings.refresh_cookie_name, path=settings.refresh_cookie_path)
