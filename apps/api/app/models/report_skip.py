"""``report_skips`` -- normalized form of ``LintResult.skipped_rules``
(spec: ``CLAUDE.md`` core principle 3, "a rule that didn't run ...
[is a] first-class, visible part of every ``LintResult`` -- never
dropped"). Populated from the same run that fills ``reports.result``;
kept alongside the JSON blob for indexed querying, never as the
passthrough source of truth (see ``app.models.report``'s docstring).
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, Index, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.report import Report


class ReportSkip(Base):
    __tablename__ = "report_skips"
    __table_args__ = (Index("ix_report_skips_report", "report_id"),)

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    report_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("reports.id"), nullable=False, index=True
    )
    rule_id: Mapped[str] = mapped_column(String(100), nullable=False)
    reason: Mapped[str] = mapped_column(String(50), nullable=False)

    report: Mapped[Report] = relationship(back_populates="skipped_rules")
