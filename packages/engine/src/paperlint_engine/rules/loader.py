"""Loads a rule spec from a YAML file.

The on-disk format is a flat YAML list of rule entries (spec §9.1); the
``template_id`` is taken from the file's stem, e.g.
``specs/ieee-conference.yaml`` becomes ``ieee-conference`` -- the same
identifier stored on ``projects.template_id`` (spec §14).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from paperlint_engine.rules.spec import EngineKind, Rule, RuleSpec

_REQUIRED_FIELDS = {
    "id",
    "scope",
    "check",
    "severity",
    "engine",
    "message",
    "source",
}


def load_rule_spec(file_path: str | Path) -> RuleSpec:
    path = Path(file_path)
    raw = yaml.safe_load(path.read_text())

    if not isinstance(raw, list):
        raise ValueError(f"{path}: rule spec must be a YAML list of rule entries")

    rules = [_parse_rule(entry, path) for entry in raw]
    return RuleSpec(template_id=path.stem, rules=rules)


def _parse_rule(entry: dict[str, Any], path: Path) -> Rule:
    missing = _REQUIRED_FIELDS - entry.keys()
    if missing:
        raise ValueError(
            f"{path}: rule entry {entry.get('id', '<unknown>')!r} "
            f"is missing required field(s): {sorted(missing)}"
        )

    return Rule(
        id=entry["id"],
        scope=entry["scope"],
        check=entry["check"],
        severity=entry["severity"],
        engine=EngineKind(entry["engine"]),
        message=entry["message"],
        source=entry["source"],
        params=entry.get("params", {}),
    )
