"""Rule spec loading and validation tests (Phase 1B).

Every validation failure must be caught at load time (not the first
time a broken rule happens to run) and must name the file, the rule
id, and the specific problem -- see ``rules/loader.py``.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from paperlint_engine.enums import RuleEngine
from paperlint_engine.rules import RuleSpecError, load_spec

# Package data (Phase 2, spec 2.0.a) -- not a repo-root specs/ directory.
SPECS_DIR = Path(__file__).resolve().parents[1] / "src" / "paperlint_engine" / "specs"


# --------------------------------------------------------------------------
# Real specs load correctly
# --------------------------------------------------------------------------


def test_ieee_spec_loads_with_expected_rule_count_and_version():
    """Phase 2 target: 25-30 *executing* (non-llm) rules -- see the spec
    file's own header comment for the full rule list; this test locks
    the count/ratio, not the exact id set, which would make adding a
    representative rule a required test edit for no real reason.
    """

    spec = load_spec(SPECS_DIR / "ieee-conference.yaml")

    assert spec.template_id == "ieee-conference"
    assert spec.aliases == ["ieee"]
    assert spec.spec_version == "2.0.0"

    executing = [r for r in spec.rules if r.engine is not RuleEngine.LLM]
    assert 25 <= len(executing) <= 30
    assert len({r.id for r in spec.rules}) == len(spec.rules)  # no accidental duplicates


def test_elsevier_spec_loads_with_expected_rule_count_and_version():
    """Phase 2 target: 12-15 executing rules -- thin relative to IEEE by
    design (spec §9.3: Elsevier proves the abstraction, not full depth).
    """

    spec = load_spec(SPECS_DIR / "elsevier-generic.yaml")

    assert spec.template_id == "elsevier-generic"
    assert spec.aliases == ["elsevier"]
    assert spec.spec_version == "2.0.0"

    executing = [r for r in spec.rules if r.engine is not RuleEngine.LLM]
    assert 12 <= len(executing) <= 15
    assert len({r.id for r in spec.rules}) == len(spec.rules)


def test_ieee_spec_has_exactly_one_llm_rule():
    spec = load_spec(SPECS_DIR / "ieee-conference.yaml")
    llm_rules = [r for r in spec.rules if r.engine is RuleEngine.LLM]

    assert [r.id for r in llm_rules] == ["IEEE-ABS-002"]


# --------------------------------------------------------------------------
# Validation failures
# --------------------------------------------------------------------------


def _write_spec(tmp_path: Path, rules_yaml: str) -> Path:
    path = tmp_path / "test-spec.yaml"
    path.write_text(
        'template_id: "test-template"\n'
        'template_name: "Test Template"\n'
        'spec_version: "1.0.0"\n'
        f"rules:\n{rules_yaml}"
    )
    return path


def test_missing_required_field_names_rule_and_field(tmp_path):
    path = _write_spec(
        tmp_path,
        """  - id: TEST-001
    scope: abstract
    check: word_count
    params: {}
    severity: error
    message: "missing the engine field"
    source: "test"
""",
    )

    with pytest.raises(RuleSpecError) as excinfo:
        load_spec(path)

    assert "TEST-001" in str(excinfo.value)
    assert "engine" in str(excinfo.value)


def test_unknown_field_names_rule_and_field(tmp_path):
    path = _write_spec(
        tmp_path,
        """  - id: TEST-001
    scope: abstract
    check: word_count
    params: {}
    severity: error
    engine: deterministic
    message: "has a typo'd extra field"
    source: "test"
    scoep: abstract
""",
    )

    with pytest.raises(RuleSpecError) as excinfo:
        load_spec(path)

    assert "TEST-001" in str(excinfo.value)
    assert "scoep" in str(excinfo.value)


def test_duplicate_rule_id_raises_error(tmp_path):
    path = _write_spec(
        tmp_path,
        """  - id: TEST-001
    scope: abstract
    check: word_count
    params: {}
    severity: error
    engine: deterministic
    message: "first"
    source: "test"
  - id: TEST-001
    scope: conclusion
    check: word_count
    params: {}
    severity: error
    engine: deterministic
    message: "duplicate"
    source: "test"
""",
    )

    with pytest.raises(RuleSpecError) as excinfo:
        load_spec(path)

    assert "TEST-001" in str(excinfo.value)
    assert "duplicate" in str(excinfo.value).lower()


def test_unknown_check_name_raises_error_at_load_time(tmp_path):
    path = _write_spec(
        tmp_path,
        """  - id: TEST-001
    scope: abstract
    check: this_check_does_not_exist
    params: {}
    severity: error
    engine: deterministic
    message: "typo'd check name"
    source: "test"
""",
    )

    with pytest.raises(RuleSpecError) as excinfo:
        load_spec(path)

    assert "TEST-001" in str(excinfo.value)
    assert "this_check_does_not_exist" in str(excinfo.value)


def test_invalid_severity_raises_error(tmp_path):
    path = _write_spec(
        tmp_path,
        """  - id: TEST-001
    scope: abstract
    check: word_count
    params: {}
    severity: catastrophic
    engine: deterministic
    message: "bad severity"
    source: "test"
""",
    )

    with pytest.raises(RuleSpecError) as excinfo:
        load_spec(path)

    assert "TEST-001" in str(excinfo.value)
    assert "severity" in str(excinfo.value)


def test_invalid_engine_raises_error(tmp_path):
    path = _write_spec(
        tmp_path,
        """  - id: TEST-001
    scope: abstract
    check: word_count
    params: {}
    severity: error
    engine: quantum
    message: "bad engine"
    source: "test"
""",
    )

    with pytest.raises(RuleSpecError) as excinfo:
        load_spec(path)

    assert "TEST-001" in str(excinfo.value)
    assert "engine" in str(excinfo.value)


def test_missing_top_level_keys_raise_clear_error(tmp_path):
    path = tmp_path / "no-version.yaml"
    path.write_text("rules: []\n")

    with pytest.raises(RuleSpecError) as excinfo:
        load_spec(path)

    assert "spec_version" in str(excinfo.value)
