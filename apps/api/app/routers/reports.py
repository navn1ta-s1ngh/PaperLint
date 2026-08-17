"""Reports router boundary. Phase 5 (spec §15): job dispatch, status, and the
issue list a report resolves to. This router persists and serves report/issue
rows -- it never computes them; that's the engine's job (spec §6.3).

Routes are wired and return HTTP 501 rather than faking a response --
there is no job dispatch or persistence logic behind them yet.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/reports", tags=["reports"])

_NOT_IMPLEMENTED = "report dispatch/retrieval is Phase 5 work — see spec §15"


@router.get("/{report_id}", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def get_report(report_id: str) -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("/{report_id}/issues", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def list_issues(report_id: str) -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
