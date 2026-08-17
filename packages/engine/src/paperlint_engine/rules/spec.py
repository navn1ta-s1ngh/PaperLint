"""Rule and rule-spec data shapes.

Rules are data (spec §5.4, §9.1): a template's rule spec is a YAML file
listing rule entries like the example below, never Python code.

    - id: IEEE-ABS-001
      scope: abstract
      check: word_count
      params: { min: 150, max: 250 }
      severity: error
      engine: deterministic
      message: "IEEE abstracts should be 150-250 words"
      source: "IEEE Conference Template §II.A"

``engine`` records which branch of the deterministic/LLM split (spec
§8) the rule belongs to, so the split is explicit and auditable in the
spec itself rather than inferred from which module happens to run it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class EngineKind(str, Enum):
    DETERMINISTIC = "deterministic"
    LLM = "llm"


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    scope: str
    check: str
    severity: str
    engine: EngineKind
    message: str
    source: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class RuleSpec:
    """A template's full set of rules, e.g. loaded from ``specs/ieee-conference.yaml``."""

    template_id: str
    rules: list[Rule]
