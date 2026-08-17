"""Rule spec loading: turns a template's YAML file into a :class:`RuleSpec`."""

from paperlint_engine.rules.loader import load_rule_spec
from paperlint_engine.rules.spec import EngineKind, Rule, RuleSpec

__all__ = ["EngineKind", "Rule", "RuleSpec", "load_rule_spec"]
