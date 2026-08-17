"""The output shape of the engine: a single lint finding.

Both branches of the deterministic/LLM split (spec §8) emit issues in
this same shape. A consumer cannot tell which branch produced an issue
structurally -- only ``engine_source`` records that.
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

from paperlint_engine.model.location import BlockLocation


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


class EngineSource(str, Enum):
    """Which branch of the deterministic/LLM split produced this issue."""

    DETERMINISTIC = "deterministic"
    LLM = "llm"


@dataclass(frozen=True, slots=True)
class Issue:
    """A single violation, traceable to the rule and spec section that raised it."""

    rule_id: str
    severity: Severity
    engine_source: EngineSource
    location: BlockLocation
    message: str
    source: str
    suggestion: str | None = None
