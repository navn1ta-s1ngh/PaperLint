"""Projects router boundary. Phase 4 (spec §15): users -> projects CRUD.

Routes are wired and return HTTP 501 rather than faking a response --
there is no persistence logic behind them yet.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/projects", tags=["projects"])

_NOT_IMPLEMENTED = "project persistence is Phase 4 work — see spec §15"


@router.get("", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def list_projects() -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def create_project() -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("/{project_id}", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def get_project(project_id: str) -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
