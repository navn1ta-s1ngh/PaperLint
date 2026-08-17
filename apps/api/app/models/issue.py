"""``issues`` -- many per report (spec §14).

Location columns (``block_id``, ``paragraph_index``, ``section_path``)
mirror the engine's location model exactly (``paperlint_engine.model.
location.BlockLocation``, spec §7.4) -- ``block_id`` is authoritative
and what the frontend navigates on; the other two are context and
fallback. ``engine_source`` records which branch of the deterministic/
LLM split (spec §8) produced the issue, mirroring
``paperlint_engine.issues.EngineSource``.

``(report_id, rule_id)`` and ``(report_id, section_path)`` are indexed
because the version-comparison query (spec §9.4) depends on them.
"""

from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Enum, ForeignKey, Index, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.report import Report


class IssueSeverity(str, enum.Enum):
    ERROR = "error"
    WARNING = "warning"


class IssueEngineSource(str, enum.Enum):
    DETERMINISTIC = "deterministic"
    LLM = "llm"


class Issue(Base):
    __tablename__ = "issues"
    __table_args__ = (
        Index("ix_issues_report_rule", "report_id", "rule_id"),
        Index("ix_issues_report_section", "report_id", "section_path"),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    report_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("reports.id"), nullable=False, index=True
    )
    rule_id: Mapped[str] = mapped_column(String(100), nullable=False)
    severity: Mapped[IssueSeverity] = mapped_column(
        Enum(IssueSeverity, name="issue_severity"), nullable=False
    )
    engine_source: Mapped[IssueEngineSource] = mapped_column(
        Enum(IssueEngineSource, name="issue_engine_source"), nullable=False
    )

    # Location model (spec §7.4) -- block_id is authoritative.
    block_id: Mapped[str] = mapped_column(String(50), nullable=False)
    paragraph_index: Mapped[int] = mapped_column(Integer, nullable=False)
    section_path: Mapped[str] = mapped_column(String(255), nullable=False)

    message: Mapped[str] = mapped_column(Text, nullable=False)
    source: Mapped[str] = mapped_column(Text, nullable=False)
    suggestion: Mapped[str | None] = mapped_column(Text)

    report: Mapped[Report] = relationship(back_populates="issues")
