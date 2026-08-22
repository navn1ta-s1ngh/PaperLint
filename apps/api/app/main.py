"""FastAPI application entrypoint.

Owns auth, persistence, presigned URLs, and job dispatch (spec §6.3).
Contains no linting logic -- that lives in ``packages/engine`` and is
invoked through ``app.services.analysis`` only, never reimplemented here.

Every route lives under ``/api/v1`` (``docs/API_CONTRACT.md``'s base
path); ``/health`` stays unprefixed since it isn't part of the contract.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import get_settings
from app.core.errors import APIError
from app.routers import auth, projects, reports, versions

logger = logging.getLogger("paperlint.api")

settings = get_settings()


@asynccontextmanager
async def _lifespan(app: FastAPI):
    # Best-effort: local dev/CI should have MinIO reachable via
    # docker-compose, but a missing/unreachable storage backend at import
    # time must never crash the whole app (routes that actually need
    # storage will surface a real error when they're called).
    try:
        from app.services.storage import get_storage_client

        get_storage_client().ensure_bucket()
    except Exception:  # noqa: BLE001
        logger.warning("could not ensure storage bucket exists at startup", exc_info=True)
    yield


app = FastAPI(title="PaperLint API", version=settings.engine_version, lifespan=_lifespan)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(auth.router)
api_router.include_router(projects.router)
api_router.include_router(versions.router)
api_router.include_router(reports.router)
app.include_router(api_router)


@app.exception_handler(APIError)
def handle_api_error(request: Request, exc: APIError) -> JSONResponse:
    return JSONResponse(
        status_code=exc.status_code, content={"error": {"code": exc.code, "message": exc.message}}
    )


@app.exception_handler(RequestValidationError)
def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # A malformed request body/query -- always VALIDATION_ERROR (400) per
    # the contract's error table, regardless of which field failed.
    return JSONResponse(
        status_code=400,
        content={"error": {"code": "VALIDATION_ERROR", "message": str(exc.errors())}},
    )


_STATUS_TO_CODE = {
    401: "UNAUTHENTICATED",
    403: "FORBIDDEN",
    404: "NOT_FOUND",
    409: "CONFLICT",
    413: "PAYLOAD_TOO_LARGE",
    415: "UNSUPPORTED_MEDIA_TYPE",
}


@app.exception_handler(StarletteHTTPException)
def handle_http_exception(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    # Fallback for any raw HTTPException (e.g. FastAPI's own 404 for an
    # unmatched route) -- still wrapped in the one error envelope every
    # non-2xx response uses.
    code = _STATUS_TO_CODE.get(exc.status_code, "INTERNAL_ERROR")
    return JSONResponse(
        status_code=exc.status_code, content={"error": {"code": code, "message": str(exc.detail)}}
    )


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
