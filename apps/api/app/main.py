"""FastAPI application entrypoint.

Owns auth, persistence, presigned URLs, and job dispatch (spec §6.3).
Contains no linting logic -- that lives in ``packages/engine`` and is
invoked from ``worker``, never from here directly.
"""

from __future__ import annotations

from fastapi import FastAPI

from app.core.config import get_settings
from app.routers import auth, documents, projects, reports

settings = get_settings()

app = FastAPI(title="PaperLint API", version=settings.engine_version)

app.include_router(auth.router)
app.include_router(projects.router)
app.include_router(documents.router)
app.include_router(reports.router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
