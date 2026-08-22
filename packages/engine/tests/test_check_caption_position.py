"""``caption_position`` tests, run against real parsed fixtures. Both
targets (figure, table) are exercised on both the valid and invalid
fixture, since ieee-valid.docx gets the position right for each and
ieee-invalid.docx gets both wrong in opposite directions (figure caption
placed above when below is required; table caption placed below when
above is required).
"""

from __future__ import annotations

from pathlib import Path

import pytest
from paperlint_engine.checks.caption_position import caption_position
from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.parser import parse_docx
from paperlint_engine.rules.spec import Rule
from paperlint_engine.scope_resolver import resolve_scope

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _rule(target: str, position: str) -> Rule:
    return Rule(
        id=f"TEST-{target.upper()}-CAP-001",
        scope="document",
        check="caption_position",
        severity=Severity.ERROR,
        engine=RuleEngine.DETERMINISTIC,
        message=f"{target} caption position check",
        source="test fixture",
        params={"target": target, "position": position},
    )


@pytest.fixture(scope="module")
def ieee_valid():
    return parse_docx(FIXTURES_DIR / "ieee-valid.docx")


@pytest.fixture(scope="module")
def ieee_invalid():
    return parse_docx(FIXTURES_DIR / "ieee-invalid.docx")


def test_figure_caption_in_the_required_position_produces_no_issue(ieee_valid):
    nodes = resolve_scope(ieee_valid, "document")
    assert caption_position(nodes, _rule("figure", "below")) == []


def test_table_caption_in_the_required_position_produces_no_issue(ieee_valid):
    nodes = resolve_scope(ieee_valid, "document")
    assert caption_position(nodes, _rule("table", "above")) == []


def test_figure_caption_in_the_wrong_position_produces_one_issue(ieee_invalid):
    nodes = resolve_scope(ieee_invalid, "document")
    issues = caption_position(nodes, _rule("figure", "below"))

    assert len(issues) == 1
    assert issues[0].metadata["found_position"] == "above"
    assert issues[0].metadata["required_position"] == "below"


def test_table_caption_in_the_wrong_position_produces_one_issue(ieee_invalid):
    nodes = resolve_scope(ieee_invalid, "document")
    issues = caption_position(nodes, _rule("table", "above"))

    assert len(issues) == 1
    assert issues[0].metadata["found_position"] == "below"
    assert issues[0].metadata["required_position"] == "above"


def test_figure_with_no_caption_at_all_is_not_flagged():
    """caption_position only judges wrong-side captions -- a missing
    caption is ``caption_present``'s finding, a different check.
    """

    from paperlint_engine.model.document import Document, DocumentMetadata, Figure

    figure = Figure(
        block_id="figure-1",
        figure_index=1,
        paragraph_index=0,
        section_path=[],
        caption_block_id=None,
    )
    document = Document(metadata=DocumentMetadata(filename="no-caption.docx"), blocks=[figure])
    nodes = resolve_scope(document, "document")

    assert caption_position(nodes, _rule("figure", "below")) == []
