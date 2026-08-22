"""Reports router: the ``LintResult`` passthrough endpoint
(``docs/API_CONTRACT.md``).

This router persists and serves report rows -- it never computes them;
that's the engine's job (spec §6.3). No separate ``/{report_id}/issues``
route: the contract only specifies ``GET /reports/{id}``, whose
``result.issues`` already carries the full issue list verbatim.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.schemas.report import ReportEnvelope
from app.services.ownership import get_owned_report

router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/{report_id}", response_model=ReportEnvelope)
def get_report(
    report_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReportEnvelope:
    report = get_owned_report(db, report_id, current_user.id)
    return ReportEnvelope(
        report_id=report.id,
        version_id=report.version_id,
        status=report.status.value,
        started_at=report.started_at,
        completed_at=report.completed_at,
        # Only ever populated once the job itself is `completed` -- see
        # docs/API_CONTRACT.md's `GET /reports/{id}`.
        result=report.result,
    )
