"""Shared enums used on both sides of the rule pipeline: a ``Rule``'s
declared ``severity``/``engine``, and the matching fields an ``Issue``
it produces carries. Kept in one module, imported by both
``rules/spec.py`` and ``issues.py``, rather than defined in either --
neither module conceptually owns the other, and duplicating the enum in
both places (as an earlier scaffold did with ``EngineKind`` vs
``EngineSource``) invites the two definitions to drift apart.
"""

from __future__ import annotations

from enum import Enum


class Severity(str, Enum):
    ERROR = "error"
    WARNING = "warning"


class RuleEngine(str, Enum):
    """Which branch of the deterministic/LLM split (spec §8) a rule
    belongs to, and which branch produced a given issue.
    """

    DETERMINISTIC = "deterministic"
    LLM = "llm"
