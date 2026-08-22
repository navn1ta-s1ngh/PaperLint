"""The output shape of the engine: a single lint finding.

Both branches of the deterministic/LLM split (spec §8) emit issues in
this same shape. A consumer cannot tell which branch produced an issue
structurally -- only ``engine_source`` records that, reusing the same
``RuleEngine`` enum a ``Rule``'s own ``engine`` field carries (spec §9.1:
"the ``engine`` field makes the split explicit and auditable").
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.model.location import IssueLocation

__all__ = ["Issue", "RuleEngine", "Severity"]


@dataclass(frozen=True, slots=True)
class Issue:
    """A single violation, traceable to the rule and spec section that raised it.

    ``suggestion`` is always ``None`` in this phase -- no check yet
    generates one. ``metadata`` is check-specific supplementary data
    (e.g. ``word_count``'s actual count); ``None`` when a check has
    nothing extra to report.
    """

    rule_id: str
    severity: Severity
    engine_source: RuleEngine
    location: IssueLocation
    message: str
    source: str
    suggestion: str | None = None
    metadata: dict[str, Any] | None = None
