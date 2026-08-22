"""Rule spec loading: turns a template's YAML file into a validated
:class:`RuleSpec`, or raises :class:`RuleSpecError` naming exactly what's
wrong. :func:`discover_templates` resolves a ``--template`` value across
every spec in a directory (Phase 2).
"""

from paperlint_engine.enums import RuleEngine
from paperlint_engine.rules.discovery import discover_templates
from paperlint_engine.rules.errors import RuleSpecError
from paperlint_engine.rules.loader import load_spec
from paperlint_engine.rules.spec import Rule, RuleSpec

__all__ = [
    "Rule",
    "RuleEngine",
    "RuleSpec",
    "RuleSpecError",
    "discover_templates",
    "load_spec",
]
