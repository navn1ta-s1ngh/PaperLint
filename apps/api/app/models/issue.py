"""``issues`` -- many per report (spec §14).

Location columns (``block_id``, ``paragraph_index``, ``section_path``)
mirror the engine's location model exactly (``paperlint_engine.model.
location.IssueLocation``, spec §7.4) -- ``block_id`` is authoritative
and what the frontend navigates on; the other two are context and
fallback. ``engine_source`` records which branch of the deterministic/
LLM split (spec §8) produced the issue, mirroring
``paperlint_engine.enums.RuleEngine``.

``(report_id, rule_id)`` and ``(report_id, section_path)`` are indexed
because the version-comparison query (spec §9.4) depends on them.

``metadata_`` (column name ``metadata`` -- ``metadata`` itself is reserved
on every SQLAlchemy declarative model for ``Base.metadata``) is not in
the column list the Phase 3 brief spells out, but is added anyway:
``docs/API_CONTRACT.md``'s ``GET /projects/{id}/compare`` returns "full
Issue objects (the engine's own shape, same as inside ``result.issues``)"
for resolved/new/persisting, and the engine's own ``Issue`` dataclass
(``paperlint_engine.issues.Issue``) carries a ``metadata`` field (e.g.
``word_count``'s actual count). Without storing it here, compare's output
would silently drop a field every other Issue-shaped payload in the API
has -- this table is a query index for compare, not the passthrough path
for ``GET /reports/{id}`` (that's ``reports.result``, see that model), so
keeping it complete is cheap and avoids a second, thinner Issue shape
existing anywhere in the API's wire format.
"""

from __future__ import annotations

import enum
import uuid
from typing import TYPE_CHECKING, Any

from sqlalchemy import JSON, Enum, ForeignKey, Index, Integer, String, Text, Uuid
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

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("reports.id"), nullable=False, index=True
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
    metadata_: Mapped[dict[str, Any] | None] = mapped_column("metadata", JSON, nullable=True)

    report: Mapped[Report] = relationship(back_populates="issues")
