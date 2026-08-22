"""``required_section`` tests, run against real parsed fixtures via the
real scope resolver -- not hand-built trees (spec §13.3's principle,
extended to the rule pipeline).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from paperlint_engine.checks.required_section import required_section
from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.parser import parse_docx
from paperlint_engine.rules.spec import Rule
from paperlint_engine.scope_resolver import resolve_scope

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _rule(section: str, **param_overrides) -> Rule:
    params = {"section": section, "allow_empty": False}
    params.update(param_overrides)
    return Rule(
        id="TEST-SEC-001",
        scope="document",
        check="required_section",
        severity=Severity.ERROR,
        engine=RuleEngine.DETERMINISTIC,
        message="section check",
        source="test fixture",
        params=params,
    )


@pytest.fixture(scope="module")
def ieee_valid():
    return parse_docx(FIXTURES_DIR / "ieee-valid.docx")


@pytest.fixture(scope="module")
def ieee_invalid():
    return parse_docx(FIXTURES_DIR / "ieee-invalid.docx")


def test_present_and_non_empty_section_produces_no_issue(ieee_valid):
    nodes = resolve_scope(ieee_valid, "document")
    assert required_section(nodes, _rule("Introduction")) == []


def test_missing_section_produces_one_issue(ieee_invalid):
    nodes = resolve_scope(ieee_invalid, "document")
    issues = required_section(nodes, _rule("Introduction"))

    assert len(issues) == 1
    assert issues[0].metadata == {"section": "Introduction", "reason": "missing"}


def test_present_but_empty_section_produces_one_issue(ieee_invalid):
    """ieee-invalid.docx's Conclusion heading exists but is immediately
    followed by References with no content in between -- the "present
    but empty" case distinct from "missing" above.
    """

    nodes = resolve_scope(ieee_invalid, "document")
    issues = required_section(nodes, _rule("Conclusion"))

    assert len(issues) == 1
    assert issues[0].metadata == {"section": "Conclusion", "reason": "empty"}
    assert issues[0].location.block_id.startswith("heading-")


def test_allow_empty_suppresses_the_empty_case(ieee_invalid):
    nodes = resolve_scope(ieee_invalid, "document")
    issues = required_section(nodes, _rule("Conclusion", allow_empty=True))
    assert issues == []


def test_allow_empty_does_not_suppress_the_missing_case(ieee_invalid):
    """allow_empty only concerns a section that exists with no content --
    it has no bearing on a section that isn't there at all.
    """

    nodes = resolve_scope(ieee_invalid, "document")
    issues = required_section(nodes, _rule("Introduction", allow_empty=True))
    assert len(issues) == 1
    assert issues[0].metadata["reason"] == "missing"


def test_section_matching_is_case_insensitive(ieee_valid):
    nodes = resolve_scope(ieee_valid, "document")
    assert required_section(nodes, _rule("introduction")) == []
    assert required_section(nodes, _rule("INTRODUCTION")) == []
