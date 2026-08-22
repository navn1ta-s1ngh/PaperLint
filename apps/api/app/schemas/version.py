"""Pydantic request/response shapes for ``POST /projects/{id}/versions``
(``docs/API_CONTRACT.md``).

One endpoint, not two: it both creates the ``Version`` row and returns a
presigned upload URL in the same response -- see the Phase 3 report for
why the scaffold's original presign-then-register split was collapsed to
match the contract.
"""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel


class VersionCreateRequest(BaseModel):
    filename: str
    content_type: str


class VersionCreateResponse(BaseModel):
    version_id: uuid.UUID
    version_no: int
    upload_url: str
    upload_method: str = "PUT"
    expires_at: datetime
