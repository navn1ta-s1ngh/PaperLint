"""Pydantic request/response shapes for the documents (version upload) router.
Phase 4 (spec §15)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class VersionCreate(BaseModel):
    """Registers a version after the client has uploaded to the presigned URL."""

    storage_key: str
    file_hash: str


class VersionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    project_id: uuid.UUID
    version_no: int
    uploaded_at: datetime
