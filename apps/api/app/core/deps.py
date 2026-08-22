"""Shared FastAPI dependencies: the DB session and the protected-route
auth dependency (spec §11: "Protected routes via a FastAPI dependency").
"""

from __future__ import annotations

import uuid

from fastapi import Depends, Request
from sqlalchemy.orm import Session

from app.core import security
from app.core.config import get_settings
from app.core.db import get_db
from app.core.errors import unauthenticated
from app.models.user import User

__all__ = ["get_db", "get_current_user"]


def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    settings = get_settings()
    token = request.cookies.get(settings.access_cookie_name)
    if not token:
        raise unauthenticated("missing access token")

    try:
        payload = security.decode_access_token(token)
    except ValueError:
        raise unauthenticated("invalid or expired access token") from None

    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError):
        raise unauthenticated("invalid access token") from None

    user = db.get(User, user_id)
    if user is None:
        raise unauthenticated("invalid access token")
    return user
