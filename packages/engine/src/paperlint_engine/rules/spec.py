"""Rule and rule-spec data shapes.

Rules are data (spec §5.4, §9.1): a template's rule spec is a YAML file
listing rule entries like the example below, never Python code.

    template_id: "ieee-conference"
    template_name: "IEEE Conference"
    spec_version: "1.0.0"
    rules:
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
from typing import Any

from paperlint_engine.enums import RuleEngine, Severity


@dataclass(frozen=True, slots=True)
class Rule:
    id: str
    scope: str
    check: str
    severity: Severity
    engine: RuleEngine
    message: str
    source: str
    params: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class RuleSpec:
    """A template's full set of rules, e.g. loaded from
    ``paperlint_engine/specs/ieee-conference.yaml``.

    ``template_id``, ``template_name``, and ``spec_version`` are all
    read verbatim from the YAML file's top-level keys -- none are
    derived (``template_id`` was filename-derived through Phase 1C;
    Phase 1D made it an explicit field instead, spec-authored like the
    other two, so a file rename can never silently change a template's
    identity). ``template_id`` is the canonical, unambiguous identifier
    (``"ieee-conference"``, not the bare ``"ieee"`` Phase 1D shipped --
    IEEE publishes distinct conference and journal templates, so the
    bare form doesn't stay unambiguous). ``aliases`` (Phase 2, optional,
    defaults to none) are shorter forms the CLI's ``--template`` also
    accepts -- see ``rules/discovery.py`` for resolution and
    cross-spec duplicate detection, which can't happen here since a
    single ``load_spec`` call only ever sees one file. ``spec_version``
    is what a persisted ``Report`` uses to trace itself back to the
    exact ruleset that produced it (spec §14).
    """

    template_id: str
    template_name: str
    spec_version: str
    rules: list[Rule]
    aliases: list[str] = field(default_factory=list)
