"""Pydantic response shapes for the reports router. Phase 5 (spec §15)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.report import ReportStatus
from app.schemas.issue import IssueRead


class ReportRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_id: uuid.UUID
    status: ReportStatus
    engine_version: str
    spec_version: str
    started_at: datetime | None
    completed_at: datetime | None


class ReportDetail(ReportRead):
    issues: list[IssueRead] = []
