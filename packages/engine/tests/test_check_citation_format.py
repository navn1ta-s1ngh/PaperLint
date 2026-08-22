"""``citation_format`` tests, run against real parsed fixtures -- both
``numeric`` (IEEE) and ``author_year`` (Elsevier) styles, since the
``style`` param must be honoured for both from day one, not just
assumed to be bracketed numerals.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from paperlint_engine.checks.citation_format import citation_format
from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.parser import parse_docx
from paperlint_engine.rules.spec import Rule
from paperlint_engine.scope_resolver import resolve_scope

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _rule(style: str) -> Rule:
    return Rule(
        id="TEST-CIT-FORMAT-001",
        scope="body",
        check="citation_format",
        severity=Severity.ERROR,
        engine=RuleEngine.DETERMINISTIC,
        message="citation format check",
        source="test fixture",
        params={"style": style},
    )


def test_numeric_style_produces_no_issue_on_conforming_document():
    document = parse_docx(FIXTURES_DIR / "ieee-valid.docx")
    nodes = resolve_scope(document, "body")
    assert citation_format(nodes, _rule("numeric")) == []


def test_numeric_style_flags_author_year_citation():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    nodes = resolve_scope(document, "body")
    issues = citation_format(nodes, _rule("numeric"))

    assert len(issues) == 1
    assert issues[0].metadata["found"] == "(Smith, 2020)"
    assert issues[0].metadata["found_style"] == "author_year"


def test_author_year_style_produces_no_issue_on_conforming_document():
    document = parse_docx(FIXTURES_DIR / "elsevier-valid.docx")
    nodes = resolve_scope(document, "body")
    assert citation_format(nodes, _rule("author_year")) == []


def test_author_year_style_flags_numeric_citation():
    document = parse_docx(FIXTURES_DIR / "elsevier-invalid.docx")
    nodes = resolve_scope(document, "body")
    issues = citation_format(nodes, _rule("author_year"))

    assert len(issues) == 1
    assert issues[0].metadata["found"] == "[1]"
    assert issues[0].metadata["found_style"] == "numeric"


def test_unknown_style_raises_not_implemented():
    with pytest.raises(NotImplementedError):
        citation_format([], _rule("chicago"))
