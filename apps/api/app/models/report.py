"""``reports`` -- one analysis run per version (spec §14).

``engine_version`` and ``spec_version`` together mean a report can
always be traced to the exact engine build and ruleset that produced
it (spec §14).

``status`` here is the *job's* status (``running`` | ``completed`` |
``failed``, per ``docs/API_CONTRACT.md``'s ``GET /reports/{id}``) --
not to be confused with the engine's own ``LintStatus``
(``completed`` | ``completed_with_errors``), which lives *inside*
``result`` once the job itself is ``completed``.

``result`` stores ``paperlint_engine.model.serialize.to_dict(lint_result)``
verbatim -- this is what makes the "``GET /reports/{id}`` returns the
engine's ``LintResult`` verbatim" hard rule (``CLAUDE.md``,
``docs/API_CONTRACT.md``) trivial to satisfy: the response handler
returns this column's contents directly under ``result``, with no
reshaping step that could drift from the engine's own JSON shape.
``issues``/``report_skips``/``report_rule_errors`` (normalized tables)
are populated from the *same* run for indexed querying -- the version
comparison endpoint needs ``(report_id, rule_id)``/``(report_id,
section_path)`` lookups a JSON blob can't serve efficiently -- but
``result`` is always the source of truth for the passthrough response,
never reconstructed from the normalized rows.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, DateTime, Enum, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.issue import Issue
    from app.models.report_rule_error import ReportRuleError
    from app.models.report_skip import ReportSkip
    from app.models.version import Version


class ReportStatus(str, enum.Enum):
    """The job's own status -- see module docstring for how this differs
    from the engine's ``LintStatus`` nested inside ``result``."""

    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Report(Base):
    __tablename__ = "reports"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    version_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("versions.id"), nullable=False, index=True
    )
    status: Mapped[ReportStatus] = mapped_column(
        Enum(ReportStatus, name="report_status"),
        nullable=False,
        default=ReportStatus.PENDING,
    )
    engine_version: Mapped[str] = mapped_column(String(50), nullable=False)
    spec_version: Mapped[str] = mapped_column(String(50), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    # Verbatim `to_dict(LintResult)` -- see module docstring. NULL until the
    # job reaches COMPLETED.
    result: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    # Set when status becomes FAILED (engine InputError / a downstream
    # exception) -- separate from `result`, which stays NULL for a failed
    # run since the engine never produced a `LintResult` at all.
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    version: Mapped[Version] = relationship(back_populates="reports")
    issues: Mapped[list[Issue]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )
    skipped_rules: Mapped[list[ReportSkip]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )
    rule_errors: Mapped[list[ReportRuleError]] = relationship(
        back_populates="report", cascade="all, delete-orphan"
    )
