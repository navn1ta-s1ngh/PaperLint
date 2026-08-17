"""Documents (version upload) router boundary. Phase 4 (spec §15): presigned
upload URLs, version registration -- files bypass the API server (spec §11).

Routes are wired and return HTTP 501 rather than faking a response --
there is no upload logic behind them yet.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/projects/{project_id}/versions", tags=["documents"])

_NOT_IMPLEMENTED = "uploads are Phase 4 work — see spec §15"


@router.post("/presign", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def presign_upload(project_id: str) -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def register_version(project_id: str) -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.get("/{version_id}", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def get_version(project_id: str, version_id: str) -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
