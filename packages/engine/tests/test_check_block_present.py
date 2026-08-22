"""``block_present`` tests.

The passing case uses a real fixture via the real scope resolver.
Neither shipped fixture has a missing/empty title (block_present is
never violated in specs/ieee-conference.yaml's own golden fixture --
see fixtures/README.md), so the failure cases hand-build minimal nodes,
the same way ``test_checks.py`` does for ``word_count``'s own edge
cases: what's under test is this check's own branching, not the
parser's ability to extract a title.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from paperlint_engine.checks.block_present import block_present
from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.model.document import Heading, Paragraph
from paperlint_engine.parser import parse_docx
from paperlint_engine.rules.spec import Rule
from paperlint_engine.scope_resolver import resolve_scope

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _rule(**param_overrides) -> Rule:
    params = {"role": "title", "allow_empty": False}
    params.update(param_overrides)
    return Rule(
        id="TEST-TITLE-001",
        scope="document",
        check="block_present",
        severity=Severity.ERROR,
        engine=RuleEngine.DETERMINISTIC,
        message="title check",
        source="test fixture",
        params=params,
    )


def test_present_and_non_empty_title_produces_no_issue():
    document = parse_docx(FIXTURES_DIR / "ieee-valid.docx")
    nodes = resolve_scope(document, "document")
    assert block_present(nodes, _rule()) == []


def test_missing_title_produces_one_issue():
    nodes = [Paragraph(block_id="p-1", text="no title here", paragraph_index=0, section_path=[])]
    issues = block_present(nodes, _rule())

    assert len(issues) == 1
    assert issues[0].metadata == {"role": "title", "reason": "missing"}


def test_empty_title_produces_one_issue():
    nodes = [Heading(block_id="heading-1", text="   ", level=0, paragraph_index=0, section_path=[])]
    issues = block_present(nodes, _rule())

    assert len(issues) == 1
    assert issues[0].metadata == {"role": "title", "reason": "empty"}
    assert issues[0].location.block_id == "heading-1"


def test_allow_empty_suppresses_the_empty_case():
    nodes = [Heading(block_id="heading-1", text="", level=0, paragraph_index=0, section_path=[])]
    assert block_present(nodes, _rule(allow_empty=True)) == []


def test_unrecognized_role_raises_not_implemented():
    with pytest.raises(NotImplementedError):
        block_present([], _rule(role="author"))
