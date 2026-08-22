"""End-to-end ``lint_document``/``lint_tree`` tests, run against the real
IEEE/Elsevier specs and real fixtures (spec §13.3's "test the parser,
not a mock of it" principle, extended to the full pipeline).

Golden-file tests (spec §13.2) live here too: each ``*-invalid``
fixture's complete issue list is compared, field for field, against
``tests/expected/<fixture>.json``. A mismatch is either an intended
change (update the golden file in the same commit) or a caught
regression -- never edit the fixture to make a golden-file test pass;
the fixture's content is the spec, the golden file is a snapshot of
what the engine currently says about it (see fixtures/README.md for
what each fixture's violations are and why).
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import pytest
from paperlint_engine import lint_document, load_spec
from paperlint_engine.lint_result import SkipReason
from paperlint_engine.model.serialize import to_dict

FIXTURES_DIR = Path(__file__).parent / "fixtures"
EXPECTED_DIR = Path(__file__).parent / "expected"
# Package data (Phase 2, spec 2.0.a) -- not a repo-root specs/ directory.
SPECS_DIR = Path(__file__).resolve().parents[1] / "src" / "paperlint_engine" / "specs"


@pytest.fixture(scope="module")
def ieee_spec():
    return load_spec(SPECS_DIR / "ieee-conference.yaml")


@pytest.fixture(scope="module")
def elsevier_spec():
    return load_spec(SPECS_DIR / "elsevier-generic.yaml")


def _load_golden(name: str) -> dict:
    return json.loads((EXPECTED_DIR / name).read_text())


# --------------------------------------------------------------------------
# *-valid fixtures: zero issues, no exceptions
# --------------------------------------------------------------------------


def test_ieee_valid_paper_has_zero_issues(ieee_spec):
    result = lint_document(FIXTURES_DIR / "ieee-valid.docx", ieee_spec)
    assert result.issues == []


def test_elsevier_valid_paper_has_zero_issues(elsevier_spec):
    result = lint_document(FIXTURES_DIR / "elsevier-valid.docx", elsevier_spec)
    assert result.issues == []


# --------------------------------------------------------------------------
# *-invalid fixtures: golden-file exact-equality comparison
# --------------------------------------------------------------------------


def test_ieee_invalid_matches_golden_file(ieee_spec):
    result = lint_document(FIXTURES_DIR / "ieee-invalid.docx", ieee_spec)
    assert to_dict(result) == _load_golden("ieee-invalid.json")


def test_elsevier_invalid_matches_golden_file(elsevier_spec):
    result = lint_document(FIXTURES_DIR / "elsevier-invalid.docx", elsevier_spec)
    assert to_dict(result) == _load_golden("elsevier-invalid.json")


def test_ieee_invalid_trips_at_least_six_distinct_rules(ieee_spec):
    """The acceptance bar from the phase spec, asserted directly rather
    than only implied by the golden file.
    """

    result = lint_document(FIXTURES_DIR / "ieee-invalid.docx", ieee_spec)
    assert len({i.rule_id for i in result.issues}) >= 6


# --------------------------------------------------------------------------
# LintResult schema (Phase 1D) -- locked explicitly, beyond what the
# golden-file equality checks above already imply
# --------------------------------------------------------------------------


def test_lint_result_top_level_keys_in_schema_order(ieee_spec):
    result = lint_document(FIXTURES_DIR / "ieee-invalid.docx", ieee_spec)
    data = to_dict(result)

    assert list(data.keys()) == [
        "schema_version",
        "engine_version",
        "spec_version",
        "template_id",
        "template_name",
        "document",
        "status",
        "summary",
        "issues",
        "skipped_rules",
        "rule_errors",
    ]
    assert data["schema_version"] == "1.0"
    assert set(data["document"].keys()) == {"filename", "file_hash", "block_count"}
    assert set(data["summary"].keys()) == {"errors", "warnings", "total", "skipped", "rule_errors"}


def test_lint_tree_leaves_file_hash_none(ieee_spec):
    """lint_tree has no file bytes to hash -- only lint_document does."""
    from paperlint_engine import lint_tree
    from paperlint_engine.parser import parse_docx

    document = parse_docx(FIXTURES_DIR / "ieee-valid.docx")
    result = lint_tree(document, ieee_spec)
    assert result.document.file_hash is None


def test_summary_counts_match_the_issue_list(ieee_spec):
    result = lint_document(FIXTURES_DIR / "ieee-invalid.docx", ieee_spec)

    assert result.summary.total == len(result.issues)
    assert result.summary.errors + result.summary.warnings == result.summary.total
    assert result.summary.skipped == len(result.skipped_rules)
    assert result.summary.rule_errors == len(result.rule_errors)


# --------------------------------------------------------------------------
# skipped_rules: no silent gaps (1C.0.d)
# --------------------------------------------------------------------------


def test_no_check_not_implemented_skips_in_ieee_spec(ieee_spec):
    """Every check specs/ieee-conference.yaml names actually executes.
    The only rule that may legitimately skip is the one engine: llm
    rule -- closing the silent-skip hole 1C.0.d identified means this
    set must never contain check_not_implemented, for either fixture.
    """

    for fixture in ("ieee-valid.docx", "ieee-invalid.docx"):
        result = lint_document(FIXTURES_DIR / fixture, ieee_spec)
        bad = [s for s in result.skipped_rules if s.reason == SkipReason.CHECK_NOT_IMPLEMENTED]
        assert bad == [], f"{fixture}: unexpected check_not_implemented skips: {bad}"


def test_no_check_not_implemented_skips_in_elsevier_spec(elsevier_spec):
    for fixture in ("elsevier-valid.docx", "elsevier-invalid.docx"):
        result = lint_document(FIXTURES_DIR / fixture, elsevier_spec)
        bad = [s for s in result.skipped_rules if s.reason == SkipReason.CHECK_NOT_IMPLEMENTED]
        assert bad == [], f"{fixture}: unexpected check_not_implemented skips: {bad}"


def test_valid_fixtures_have_no_scope_not_found_skips(ieee_spec, elsevier_spec):
    """1D.0: a *-valid fixture is a complete document by construction, so
    a rule whose scope can't be found there means either a deficient
    fixture or (as happened to IEEE-FIG-001 in 1B) a wrong scope string
    -- both bugs that must fail loudly, never blend into the ordinary
    "this section genuinely doesn't apply" skip path. llm_not_implemented
    remains an allowed skip -- it isn't a scope problem.
    """

    for spec, fixture in (
        (ieee_spec, "ieee-valid.docx"),
        (elsevier_spec, "elsevier-valid.docx"),
    ):
        result = lint_document(FIXTURES_DIR / fixture, spec)
        bad = [s for s in result.skipped_rules if s.reason == SkipReason.SCOPE_NOT_FOUND]
        assert bad == [], f"{fixture}: unexpected scope_not_found skips: {bad}"


def test_ieee_llm_rule_is_the_only_skip_on_the_valid_fixture(ieee_spec):
    result = lint_document(FIXTURES_DIR / "ieee-valid.docx", ieee_spec)
    assert [(s.rule_id, s.reason) for s in result.skipped_rules] == [
        ("IEEE-ABS-002", SkipReason.LLM_NOT_IMPLEMENTED)
    ]


def test_elsevier_spec_has_no_skips_at_all(elsevier_spec):
    """Elsevier's spec has no llm rule and every check it names is
    implemented -- both fixtures should skip nothing.
    """

    for fixture in ("elsevier-valid.docx", "elsevier-invalid.docx"):
        result = lint_document(FIXTURES_DIR / fixture, elsevier_spec)
        assert result.skipped_rules == []


def test_scope_not_found_still_skips_and_emits_no_issue():
    """1B behaviour must not regress: a rule whose scope matches nothing
    is skipped, never silently run against an empty node list. Uses a
    spec-local rule with a scope guaranteed absent from the fixture,
    rather than relying on one of the shipped specs' rules happening to
    exercise this path, so the assertion is direct rather than
    incidental.
    """

    spec_yaml = """
template_id: "test-template"
template_name: "Test Template"
spec_version: "1.0.0"
rules:
  - id: TEST-SCOPE-001
    scope: "Nonexistent Section That Cannot Match Anything"
    check: word_count
    params: {}
    severity: warning
    engine: deterministic
    message: "should never fire"
    source: "test"
"""
    with tempfile.TemporaryDirectory() as tmp:
        spec_path = Path(tmp) / "scope-not-found-spec.yaml"
        spec_path.write_text(spec_yaml)
        spec = load_spec(spec_path)
        result = lint_document(FIXTURES_DIR / "ieee-valid.docx", spec)

    assert result.issues == []
    assert [(s.rule_id, s.reason) for s in result.skipped_rules] == [
        ("TEST-SCOPE-001", SkipReason.SCOPE_NOT_FOUND)
    ]


# --------------------------------------------------------------------------
# rule_errors: a broken check degrades its own rule, not the whole run
# --------------------------------------------------------------------------


def test_a_check_raising_is_recorded_as_a_rule_error_and_others_still_run(ieee_spec, monkeypatch):
    from paperlint_engine.checks import registry

    def _broken_check(nodes, rule):
        raise RuntimeError("boom: this check is deliberately broken for the test")

    monkeypatch.setitem(registry._REGISTRY, "word_count", _broken_check)

    result = lint_document(FIXTURES_DIR / "ieee-invalid.docx", ieee_spec)

    assert [(e.rule_id, e.error) for e in result.rule_errors] == [
        ("IEEE-ABS-001", "boom: this check is deliberately broken for the test")
    ]
    assert result.status.value == "completed_with_errors"
    assert result.summary.rule_errors == 1
    # every other rule still ran -- e.g. IEEE-SEC-INTRODUCTION's "missing"
    # finding, unrelated to word_count, is still present
    assert any(i.rule_id == "IEEE-SEC-INTRODUCTION" for i in result.issues)


def test_status_is_completed_when_no_rule_errors(ieee_spec):
    result = lint_document(FIXTURES_DIR / "ieee-valid.docx", ieee_spec)
    assert result.status.value == "completed"
    assert result.rule_errors == []


# --------------------------------------------------------------------------
# Ordering and determinism
# --------------------------------------------------------------------------


def test_issues_are_sorted_by_paragraph_index_block_id_rule_id(ieee_spec):
    result = lint_document(FIXTURES_DIR / "ieee-invalid.docx", ieee_spec)
    keys = [(i.location.paragraph_index, i.location.block_id, i.rule_id) for i in result.issues]

    assert keys == sorted(keys)


def test_lint_document_is_deterministic_across_five_runs(ieee_spec):
    results = [lint_document(FIXTURES_DIR / "ieee-invalid.docx", ieee_spec) for _ in range(5)]

    fingerprints = [to_dict(result) for result in results]
    assert all(fp == fingerprints[0] for fp in fingerprints[1:])
