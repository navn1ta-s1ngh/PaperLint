"""Projects router: users -> projects CRUD, plus the version-comparison
endpoint (``docs/API_CONTRACT.md``).

Contains no linting logic (spec §6.3) -- ``template_id`` validation only
checks that the value resolves against the engine's own bundled specs
(``app.services.templates``), never interprets a rule itself.
"""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.db import get_db
from app.core.deps import get_current_user
from app.core.errors import not_found, validation_error
from app.models.issue import Issue
from app.models.project import Project
from app.models.report import Report, ReportStatus
from app.models.user import User
from app.models.version import Version
from app.schemas.project import ProjectCreate, ProjectDetailRead, ProjectListRead, ProjectRead
from app.services.issue_serialize import issue_row_to_dict
from app.services.ownership import get_owned_project
from app.services.templates import discover_bundled_templates

router = APIRouter(prefix="/projects", tags=["projects"])


@router.get("", response_model=ProjectListRead)
def list_projects(
    current_user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> dict[str, Any]:
    projects = (
        db.query(Project)
        .filter(Project.user_id == current_user.id)
        .order_by(Project.created_at)
        .all()
    )
    return {"projects": projects}


@router.post("", status_code=status.HTTP_201_CREATED, response_model=ProjectRead)
def create_project(
    payload: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Project:
    templates = discover_bundled_templates()
    if payload.template_id not in templates:
        available = ", ".join(sorted(templates)) or "(none found)"
        raise validation_error(
            f"unknown template_id {payload.template_id!r} (available: {available})"
        )

    project = Project(
        id=uuid.uuid4(),
        user_id=current_user.id,
        title=payload.title,
        template_id=payload.template_id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project


@router.get("/{project_id}", response_model=ProjectDetailRead)
def get_project(
    project_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    project = get_owned_project(db, project_id, current_user.id)
    versions = (
        db.query(Version)
        .filter(Version.project_id == project.id)
        .order_by(Version.version_no)
        .all()
    )
    return {
        "id": project.id,
        "title": project.title,
        "template_id": project.template_id,
        "created_at": project.created_at,
        "versions": versions,
    }


def _latest_completed_report(db: Session, version_id: uuid.UUID) -> Report | None:
    return (
        db.query(Report)
        .filter(Report.version_id == version_id, Report.status == ReportStatus.COMPLETED)
        .order_by(Report.completed_at.desc())
        .first()
    )


@router.get("/{project_id}/compare")
def compare_versions(
    project_id: uuid.UUID,
    from_version_id: uuid.UUID = Query(..., alias="from"),
    to_version_id: uuid.UUID = Query(..., alias="to"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Compares the two versions' most recent *completed* reports on
    ``(rule_id, section_path)`` -- never ``block_id``, which is only
    stable within one parse (spec: ``docs/API_CONTRACT.md``,
    ``ARCHITECTURE.md``'s database section).
    """

    project = get_owned_project(db, project_id, current_user.id)

    from_version = db.get(Version, from_version_id)
    if from_version is None or from_version.project_id != project.id:
        raise not_found("version not found")
    to_version = db.get(Version, to_version_id)
    if to_version is None or to_version.project_id != project.id:
        raise not_found("version not found")

    from_report = _latest_completed_report(db, from_version.id)
    to_report = _latest_completed_report(db, to_version.id)
    if from_report is None or to_report is None:
        raise not_found("one or both versions have no completed report yet")

    from_issues = db.query(Issue).filter(Issue.report_id == from_report.id).all()
    to_issues = db.query(Issue).filter(Issue.report_id == to_report.id).all()

    from_keys = {(issue.rule_id, issue.section_path) for issue in from_issues}
    to_keys = {(issue.rule_id, issue.section_path) for issue in to_issues}

    resolved = [
        issue_row_to_dict(i) for i in from_issues if (i.rule_id, i.section_path) not in to_keys
    ]
    new = [issue_row_to_dict(i) for i in to_issues if (i.rule_id, i.section_path) not in from_keys]
    persisting = [
        issue_row_to_dict(i) for i in to_issues if (i.rule_id, i.section_path) in from_keys
    ]

    return {
        "from": {"version_id": from_version.id, "report_id": from_report.id},
        "to": {"version_id": to_version.id, "report_id": to_report.id},
        "resolved": resolved,
        "new": new,
        "persisting": persisting,
    }
