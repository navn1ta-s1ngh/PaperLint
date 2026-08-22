"""``heading_structure`` tests, run against real parsed fixtures."""

from __future__ import annotations

from pathlib import Path

from paperlint_engine.checks.heading_structure import heading_structure
from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.parser import parse_docx
from paperlint_engine.rules.spec import Rule
from paperlint_engine.scope_resolver import resolve_scope

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _rule(max_level_skip: int = 1) -> Rule:
    return Rule(
        id="TEST-HEAD-001",
        scope="document",
        check="heading_structure",
        severity=Severity.WARNING,
        engine=RuleEngine.DETERMINISTIC,
        message="heading structure check",
        source="test fixture",
        params={"max_level_skip": max_level_skip},
    )


def test_valid_heading_nesting_produces_no_issue():
    document = parse_docx(FIXTURES_DIR / "ieee-valid.docx")
    nodes = resolve_scope(document, "document")
    assert heading_structure(nodes, _rule()) == []


def test_level_skip_produces_one_issue():
    """ieee-invalid.docx goes Methods (H1) -> Dataset Details (H3) with
    no H2 in between.
    """

    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    nodes = resolve_scope(document, "document")
    issues = heading_structure(nodes, _rule())

    assert len(issues) == 1
    assert issues[0].metadata == {"from_level": 1, "to_level": 3, "max_level_skip": 1}


def test_title_heading_never_participates_in_skip_detection():
    """Title (level 0) followed directly by an H1 is not a skip -- Title
    isn't a numbered section, so this is the normal, expected case
    every fixture already exercises. Asserted directly here rather than
    only relying on the *-valid fixtures happening to demonstrate it.
    """

    document = parse_docx(FIXTURES_DIR / "ieee-valid.docx")
    nodes = resolve_scope(document, "document")
    issues = heading_structure(nodes, _rule(max_level_skip=1))
    assert not any(i.metadata["from_level"] == 0 for i in issues)


def test_larger_max_level_skip_permits_the_same_skip():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    nodes = resolve_scope(document, "document")
    assert heading_structure(nodes, _rule(max_level_skip=2)) == []
