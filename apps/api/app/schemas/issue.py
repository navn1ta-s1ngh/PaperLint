"""Pydantic response shape for a single issue. Mirrors the engine's
location model (spec §7.4) and ``app.models.issue.Issue``. Phase 5 (spec §15)."""

from __future__ import annotations

import uuid

from pydantic import BaseModel, ConfigDict

from app.models.issue import IssueEngineSource, IssueSeverity


class IssueRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    rule_id: str
    severity: IssueSeverity
    engine_source: IssueEngineSource
    block_id: str
    paragraph_index: int
    section_path: str
    message: str
    source: str
    suggestion: str | None
