"""``versions`` -- each upload of a paper (spec §14).

``storage_key`` addresses the object in the storage backend
(``app.services.storage``); the file itself is never in the database or
the repo. ``file_hash`` is the content-hash key the LLM response cache
(``paperlint_engine.llm.cache``) will eventually key off of.

``file_hash`` is nullable: a version row is created by
``POST /projects/{id}/versions`` *before* the client has actually
uploaded anything (that endpoint only returns a presigned URL -- see
``docs/API_CONTRACT.md``), so the content, and therefore its hash, isn't
known yet. It's populated once ``POST /versions/{id}/analyze`` has
actually downloaded the file (``app.services.analysis``), reusing the
same ``document.file_hash`` the engine's own ``LintResult`` reports.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import DateTime, ForeignKey, Integer, String, UniqueConstraint, Uuid, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.project import Project
    from app.models.report import Report


class Version(Base):
    __tablename__ = "versions"
    __table_args__ = (UniqueConstraint("project_id", "version_no", name="uq_versions_project_no"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    project_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("projects.id"), nullable=False, index=True
    )
    version_no: Mapped[int] = mapped_column(Integer, nullable=False)
    storage_key: Mapped[str] = mapped_column(String(512), nullable=False)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    project: Mapped[Project] = relationship(back_populates="versions")
    reports: Mapped[list[Report]] = relationship(
        back_populates="version", cascade="all, delete-orphan"
    )
