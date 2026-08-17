"""Auth router boundary. Phase 4 (spec §15) -- JWT access + refresh rotation,
httpOnly cookies, self-implemented (spec §11).

Routes are wired and return HTTP 501 rather than faking a response --
there is no auth logic behind them yet.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, status

router = APIRouter(prefix="/auth", tags=["auth"])

_NOT_IMPLEMENTED = "auth is Phase 4 work — see spec §15"


@router.post("/register", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def register() -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("/login", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def login() -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)


@router.post("/refresh", status_code=status.HTTP_501_NOT_IMPLEMENTED)
def refresh() -> None:
    raise HTTPException(status.HTTP_501_NOT_IMPLEMENTED, _NOT_IMPLEMENTED)
