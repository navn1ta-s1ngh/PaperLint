"""Version upload + analysis routes (``docs/API_CONTRACT.md``).

``POST /projects/{project_id}/versions`` is the single endpoint the
contract specifies: it creates the ``Version`` row *and* returns a
presigned upload URL in one response. The scaffold this replaced split
that into a ``.../presign`` step plus a separate ``POST ""`` registration
step -- collapsed here to match the contract (see the Phase 3 report).

``POST /versions/{version_id}/analyze`` is a thin wrapper around
``app.services.analysis.analyze_version`` -- see that module for why the
actual work lives there instead of here.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.errors import unsupported_media_type
from app.models.user import User
from app.models.version import Version
from app.schemas.report import AnalyzeAccepted
from app.schemas.version import VersionCreateRequest, VersionCreateResponse
from app.services.analysis import analyze_version
from app.services.ownership import get_owned_project, get_owned_version
from app.services.storage import StorageClient, get_storage_client

router = APIRouter(tags=["versions"])


@router.post(
    "/projects/{project_id}/versions",
    status_code=status.HTTP_201_CREATED,
    response_model=VersionCreateResponse,
)
def create_version(
    project_id: uuid.UUID,
    payload: VersionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: StorageClient = Depends(get_storage_client),
) -> VersionCreateResponse:
    settings = get_settings()
    project = get_owned_project(db, project_id, current_user.id)

    if payload.content_type not in settings.allowed_upload_content_types:
        raise unsupported_media_type(
            f"unsupported content type {payload.content_type!r}; expected one of "
            f"{', '.join(settings.allowed_upload_content_types)}"
        )

    next_version_no = (
        db.query(func.coalesce(func.max(Version.version_no), 0))
        .filter(Version.project_id == project.id)
        .scalar()
        or 0
    ) + 1

    version_id = uuid.uuid4()
    storage_key = f"projects/{project.id}/versions/{version_id}/{payload.filename}"

    version = Version(
        id=version_id,
        project_id=project.id,
        version_no=next_version_no,
        storage_key=storage_key,
    )
    db.add(version)
    db.commit()

    storage.ensure_bucket()
    expires_in = settings.presigned_url_expires_seconds
    upload_url = storage.presigned_upload_url(
        storage_key, content_type=payload.content_type, expires_in=expires_in
    )
    expires_at = datetime.now(timezone.utc) + timedelta(seconds=expires_in)

    return VersionCreateResponse(
        version_id=version.id,
        version_no=version.version_no,
        upload_url=upload_url,
        upload_method="PUT",
        expires_at=expires_at,
    )


@router.post(
    "/versions/{version_id}/analyze",
    status_code=status.HTTP_202_ACCEPTED,
    response_model=AnalyzeAccepted,
)
def analyze(
    version_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    storage: StorageClient = Depends(get_storage_client),
) -> AnalyzeAccepted:
    version = get_owned_version(db, version_id, current_user.id)
    report = analyze_version(db, storage, version)
    # 202's body is fixed at "running" by the contract even though this
    # phase is synchronous (Phase 4 makes it genuinely async) -- see
    # docs/API_CONTRACT.md's `POST /versions/{id}/analyze`.
    return AnalyzeAccepted(report_id=report.id, version_id=version.id, status="running")
