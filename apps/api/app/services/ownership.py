"""Cross-user access control: every lookup by id in a protected route goes
through one of these, so "doesn't exist" and "exists but belongs to
someone else" are structurally impossible to tell apart from the outside
(``docs/API_CONTRACT.md``: ``NOT_FOUND`` "same code as a truly absent
id, deliberately: existence of another user's resource is never revealed
by the error code").
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.core.errors import not_found
from app.models.project import Project
from app.models.report import Report
from app.models.version import Version


def get_owned_project(db: Session, project_id: uuid.UUID, user_id: uuid.UUID) -> Project:
    project = db.get(Project, project_id)
    if project is None or project.user_id != user_id:
        raise not_found("project not found")
    return project


def get_owned_version(db: Session, version_id: uuid.UUID, user_id: uuid.UUID) -> Version:
    version = db.get(Version, version_id)
    if version is None or version.project.user_id != user_id:
        raise not_found("version not found")
    return version


def get_owned_report(db: Session, report_id: uuid.UUID, user_id: uuid.UUID) -> Report:
    report = db.get(Report, report_id)
    if report is None or report.version.project.user_id != user_id:
        raise not_found("report not found")
    return report
