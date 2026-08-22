"""Pydantic response shapes for the reports/analyze routes
(``docs/API_CONTRACT.md``).

``ReportEnvelope.result`` is typed as a raw ``dict`` (not a nested Pydantic
model) *deliberately* -- this is the one hard rule in the whole contract:
``GET /reports/{id}`` returns the engine's ``LintResult`` verbatim under
``result``. Modeling it field-by-field in Pydantic here would risk
silently reshaping it (renamed fields, dropped optionals, reordered keys)
the moment the engine's own schema changes; a raw ``dict`` sourced
directly from ``reports.result`` (itself ``to_dict(lint_result)``, see
``app.models.report``) is the only way to guarantee byte-for-byte
passthrough. This replaces the scaffold's old ``ReportRead``/``ReportDetail``/
``IssueRead`` reshaping, which violated that rule -- see the Phase 3 report.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from pydantic import BaseModel


class AnalyzeAccepted(BaseModel):
    """``POST /versions/{id}/analyze``'s 202 response."""

    report_id: uuid.UUID
    version_id: uuid.UUID
    status: str = "running"


class ReportEnvelope(BaseModel):
    """``GET /reports/{id}``'s 200 response."""

    report_id: uuid.UUID
    version_id: uuid.UUID
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    result: dict[str, Any] | None
