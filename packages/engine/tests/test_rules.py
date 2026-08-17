"""Rule engine golden-file tests -- Phase 2/3 (spec §15).

Once the parser lands, this file gains one test per ``*-invalid``
fixture: run ``lint_document`` for real, compare the resulting issues
against ``tests/expected/<fixture>.json`` exactly (same rule IDs,
severities, block IDs, order -- spec §13.2), plus one test per
``*-valid`` fixture asserting zero issues. Until then, this only checks
that a real spec file loads and that the checks it references are all
registered -- i.e. that ``specs/*.yaml`` and the check registry agree,
without needing a parsed document.
"""

from __future__ import annotations

from pathlib import Path

from paperlint_engine.checks import registered_checks
from paperlint_engine.rules import load_rule_spec

SPECS_DIR = Path(__file__).resolve().parents[3] / "specs"


def test_ieee_spec_loads_and_references_only_registered_checks():
    spec = load_rule_spec(SPECS_DIR / "ieee-conference.yaml")

    assert spec.template_id == "ieee-conference"
    assert spec.rules, "expected at least one representative rule"

    known = set(registered_checks())
    referenced = {rule.check for rule in spec.rules}
    unregistered = referenced - known
    assert not unregistered, (
        f"specs/ieee-conference.yaml references unregistered check(s): "
        f"{unregistered} (registered: {sorted(known)})"
    )


def test_elsevier_spec_loads_and_references_only_registered_checks():
    spec = load_rule_spec(SPECS_DIR / "elsevier-generic.yaml")

    assert spec.template_id == "elsevier-generic"
    assert spec.rules, "expected at least one representative rule"

    known = set(registered_checks())
    referenced = {rule.check for rule in spec.rules}
    unregistered = referenced - known
    assert not unregistered, (
        f"specs/elsevier-generic.yaml references unregistered check(s): "
        f"{unregistered} (registered: {sorted(known)})"
    )
