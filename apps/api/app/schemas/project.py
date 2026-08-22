"""Pydantic request/response shapes for the projects router
(``docs/API_CONTRACT.md``)."""

from __future__ import annotations

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProjectCreate(BaseModel):
    title: str
    template_id: str


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    title: str
    template_id: str
    created_at: datetime


class ProjectListRead(BaseModel):
    projects: list[ProjectRead]


class ProjectVersionSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    version_no: int
    uploaded_at: datetime


class ProjectDetailRead(ProjectRead):
    versions: list[ProjectVersionSummary]
