"""Resolves a ``--template`` value (a ``template_id`` or an alias) to a
spec file, across every spec in a directory.

Separate from ``rules/loader.py``'s per-file validation because this is
fundamentally a cross-file concern: a single ``load_spec`` call only
ever sees one YAML file and can't know whether its ``template_id`` or
an alias collides with another spec's. This module's job is exactly
that collision check, plus building the lookup table the CLI's
``--template`` flag resolves against (``cli.py``).

Deliberately a lightweight YAML peek, not a full ``load_spec`` per file:
building the "what templates exist" menu shouldn't require fully
validating every rule in every spec in the directory, only the two
top-level identity fields. A file that fails even this lightweight peek
(bad YAML, no ``template_id``) is silently excluded from the menu here
-- its own errors surface in full when someone actually tries to load
it, either directly or by selecting the template it *would* have
offered.
"""

from __future__ import annotations

from pathlib import Path

import yaml

from paperlint_engine.rules.errors import RuleSpecError


def discover_templates(specs_dir: Path) -> dict[str, Path]:
    """``{identifier: spec_file_path}`` for every ``*.yaml`` file in
    ``specs_dir``, keyed by each file's own ``template_id`` *and* every
    entry in its ``aliases`` list. Raises :class:`RuleSpecError` if two
    different files claim the same identifier (id or alias) -- a
    load-time error, not a silent "last one wins".
    """

    templates: dict[str, Path] = {}
    if not specs_dir.is_dir():
        return templates

    for path in sorted(specs_dir.glob("*.yaml")):
        try:
            raw = yaml.safe_load(path.read_text())
        except yaml.YAMLError:
            continue
        if not isinstance(raw, dict) or not isinstance(raw.get("template_id"), str):
            continue

        aliases = raw.get("aliases", [])
        if not isinstance(aliases, list):
            aliases = []

        for identifier in [raw["template_id"], *aliases]:
            if not isinstance(identifier, str):
                continue
            existing = templates.get(identifier)
            if existing is not None and existing != path:
                raise RuleSpecError(
                    f"duplicate template identifier {identifier!r}: "
                    f"claimed by both {existing} and {path}"
                )
            templates[identifier] = path

    return templates
