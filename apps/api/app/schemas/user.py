"""Wire shapes for a user, as returned by the auth endpoints
(``docs/API_CONTRACT.md``)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class UserRead(BaseModel):
    """``POST /auth/register``'s 201 response."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    created_at: datetime


class UserPublic(BaseModel):
    """``POST /auth/login``/``POST /auth/refresh``'s 200 response -- no
    ``created_at``, matching the contract's smaller shape there."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
