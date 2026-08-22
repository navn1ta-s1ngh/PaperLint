"""Loads and validates a rule spec from a YAML file.

On-disk format (spec §9.1; ``template_id``/``template_name`` added in
Phase 1D, ``aliases`` in Phase 2 -- see ``rules/spec.py`` for why
``template_id``/``template_name`` are explicit fields now rather than
filename-derived):

    template_id: "ieee-conference"
    template_name: "IEEE Conference"
    aliases: ["ieee"]
    spec_version: "1.0.0"
    rules:
      - id: ...
        scope: ...
        ...

``template_id`` matches the identifier stored on ``projects.template_id``
(spec §14). The CLI's ``--template`` flag resolves against
``template_id`` *or* any alias (``rules/discovery.py``); this module
only validates a single file's own ``aliases`` list is well-formed
(a list of strings) -- cross-spec duplicate detection needs every spec
in a directory at once, which a single ``load_spec`` call never has.

Every validation below runs at load time, not the first time a rule
happens to be evaluated (Phase 1B requirement) -- a typo'd check name
or an invalid severity value fails loudly when the spec is loaded,
with the file, the rule id, and the specific problem named, never a
bare ``KeyError``/``ValueError`` surfacing later from deep inside a
lint run.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.rules.errors import RuleSpecError
from paperlint_engine.rules.spec import Rule, RuleSpec

_REQUIRED_FIELDS = {
    "id",
    "scope",
    "check",
    "params",
    "severity",
    "engine",
    "message",
    "source",
}
_ALLOWED_FIELDS = _REQUIRED_FIELDS


_TOP_LEVEL_REQUIRED = {"template_id", "template_name", "spec_version", "rules"}


def load_spec(file_path: str | Path) -> RuleSpec:
    path = Path(file_path)
    if not path.exists():
        raise RuleSpecError(f"{path}: no such file")

    try:
        raw = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        raise RuleSpecError(f"{path}: not valid YAML: {exc}") from exc

    if not isinstance(raw, dict) or not _TOP_LEVEL_REQUIRED <= raw.keys():
        missing = _TOP_LEVEL_REQUIRED - (raw.keys() if isinstance(raw, dict) else set())
        raise RuleSpecError(
            f"{path}: rule spec must be a mapping with top-level "
            f"key(s): {sorted(missing) if missing else sorted(_TOP_LEVEL_REQUIRED)}"
        )

    template_id = raw["template_id"]
    template_name = raw["template_name"]
    spec_version = raw["spec_version"]
    raw_rules = raw["rules"]
    if not isinstance(raw_rules, list):
        raise RuleSpecError(f"{path}: 'rules' must be a list of rule entries")

    raw_aliases = raw.get("aliases", [])
    if not isinstance(raw_aliases, list) or not all(isinstance(a, str) for a in raw_aliases):
        raise RuleSpecError(f"{path}: 'aliases' must be a list of strings if present")

    # Imported lazily (not at module import time) so the checks/llm
    # packages' registration side effects are only paid for when a spec
    # is actually loaded, and to keep the rules<->checks import direction
    # obvious at the point it's actually needed. Both packages register
    # into the same registry (paperlint_engine.checks.registry) -- an
    # engine: llm rule's check name (e.g. abstract_structure, which lives
    # in llm/, not checks/ -- see llm/abstract_structure.py) must resolve
    # here too, so this validates every rule's check name the same way
    # regardless of which branch of the deterministic/LLM split it's on.
    import paperlint_engine.llm  # noqa: F401
    from paperlint_engine.checks import registered_checks

    known_checks = set(registered_checks())
    seen_ids: set[str] = set()
    rules: list[Rule] = []

    for entry in raw_rules:
        rule = _parse_rule(entry, path, known_checks)
        if rule.id in seen_ids:
            raise RuleSpecError(f"{path}: duplicate rule id {rule.id!r}")
        seen_ids.add(rule.id)
        rules.append(rule)

    return RuleSpec(
        template_id=str(template_id),
        template_name=str(template_name),
        spec_version=str(spec_version),
        rules=rules,
        aliases=list(raw_aliases),
    )


def _parse_rule(entry: dict[str, Any], path: Path, known_checks: set[str]) -> Rule:
    if not isinstance(entry, dict):
        raise RuleSpecError(f"{path}: rule entry must be a mapping, got {entry!r}")

    rule_id = entry.get("id", "<unknown>")

    missing = _REQUIRED_FIELDS - entry.keys()
    if missing:
        raise RuleSpecError(
            f"{path}: rule {rule_id!r} is missing required field(s): {sorted(missing)}"
        )

    unknown = entry.keys() - _ALLOWED_FIELDS
    if unknown:
        raise RuleSpecError(f"{path}: rule {rule_id!r} has unknown field(s): {sorted(unknown)}")

    check_name = entry["check"]
    if check_name not in known_checks:
        raise RuleSpecError(
            f"{path}: rule {rule_id!r} references unknown check {check_name!r} "
            f"(registered checks: {sorted(known_checks)})"
        )

    try:
        severity = Severity(entry["severity"])
    except ValueError:
        raise RuleSpecError(
            f"{path}: rule {rule_id!r} has invalid severity {entry['severity']!r} "
            f"(expected one of {[s.value for s in Severity]})"
        ) from None

    try:
        engine = RuleEngine(entry["engine"])
    except ValueError:
        raise RuleSpecError(
            f"{path}: rule {rule_id!r} has invalid engine {entry['engine']!r} "
            f"(expected one of {[e.value for e in RuleEngine]})"
        ) from None

    return Rule(
        id=rule_id,
        scope=entry["scope"],
        check=check_name,
        severity=severity,
        engine=engine,
        message=entry["message"],
        source=entry["source"],
        params=entry.get("params") or {},
    )
