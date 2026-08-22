"""Unit tests for individual check primitives, run against hand-built
nodes rather than parser output.

This is deliberately narrower than spec §13.3's "test the parser, not a
mock of it" -- that rule (and Phase 1B's equivalent instruction to use
real fixtures) governs tests that must prove the parser/scope resolver
can actually produce the structure a check depends on. Here we're
testing a check's own logic in isolation, the same way you'd unit test
any pure function -- see ``test_lint.py`` for the real-fixture,
end-to-end equivalent.
"""

from __future__ import annotations

from paperlint_engine.checks.registry import get_check
from paperlint_engine.checks.word_count import count_words, word_count
from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.model.document import Heading, Paragraph
from paperlint_engine.rules.spec import Rule


def _rule(**overrides) -> Rule:
    defaults = dict(
        id="TEST-WC-001",
        scope="abstract",
        check="word_count",
        severity=Severity.ERROR,
        engine=RuleEngine.DETERMINISTIC,
        message="abstract word count out of range",
        source="test fixture",
        params={"min": 2, "max": 4},
    )
    defaults.update(overrides)
    return Rule(**defaults)


def _paragraph(text: str, block_id: str = "p-1", paragraph_index: int = 1) -> Paragraph:
    return Paragraph(
        block_id=block_id, text=text, paragraph_index=paragraph_index, section_path=["Abstract"]
    )


def _heading(block_id: str = "heading-1", text: str = "Abstract") -> Heading:
    return Heading(block_id=block_id, text=text, level=1, paragraph_index=0, section_path=[text])


# --------------------------------------------------------------------------
# Registry
# --------------------------------------------------------------------------


def test_registry_returns_the_word_count_function():
    assert get_check("word_count") is word_count


# --------------------------------------------------------------------------
# word_count: range behaviour
# --------------------------------------------------------------------------


def test_within_range_produces_no_issue():
    assert word_count([_paragraph("three word count")], _rule()) == []


def test_below_minimum_produces_one_issue_with_metadata_and_verbatim_message():
    issues = word_count([_paragraph("one")], _rule())

    assert len(issues) == 1
    issue = issues[0]
    assert issue.rule_id == "TEST-WC-001"
    assert issue.message == "abstract word count out of range"
    assert issue.source == "test fixture"
    assert issue.suggestion is None
    assert issue.metadata == {"word_count": 1}
    assert issue.engine_source is RuleEngine.DETERMINISTIC


def test_above_maximum_produces_one_issue():
    issues = word_count([_paragraph("this is way more than four words")], _rule())

    assert len(issues) == 1
    assert issues[0].metadata == {"word_count": 7}


def test_min_only_bound_is_supported():
    rule = _rule(params={"min": 3})
    assert word_count([_paragraph("one two")], rule) != []
    assert word_count([_paragraph("one two three")], rule) == []


def test_max_only_bound_is_supported():
    rule = _rule(params={"max": 2})
    assert word_count([_paragraph("one two")], rule) == []
    assert word_count([_paragraph("one two three")], rule) != []


# --------------------------------------------------------------------------
# word_count: location and heading exclusion
# --------------------------------------------------------------------------


def test_location_is_block_id_of_first_node_in_scope():
    issues = word_count([_heading(), _paragraph("one")], _rule())
    assert issues[0].location.block_id == "heading-1"


def test_heading_text_does_not_count_toward_the_total():
    """If the heading's own text ("Abstract", one word) were folded into
    the count, a paragraph of exactly one word would push the total to
    two and exceed max=1 below -- so a passing result here proves the
    heading was excluded, not just that counting works.
    """

    rule = _rule(params={"max": 1})
    issues = word_count([_heading(), _paragraph("one")], rule)
    assert issues == []


# --------------------------------------------------------------------------
# Tokenization
# --------------------------------------------------------------------------


def test_hyphenated_token_counts_as_one_word():
    assert count_words("state-of-the-art") == 1


def test_slashed_token_counts_as_one_word():
    assert count_words("input/output pairs") == 2


def test_bracketed_citation_marker_counts_as_zero():
    assert count_words("see [12] for details") == 3


def test_parenthesised_year_counts_as_zero():
    assert count_words("Smith (2020) argued") == 2


def test_decimal_number_counts_as_one_word():
    assert count_words("the value is 3.14 exactly") == 5


def test_pure_punctuation_token_counts_as_zero():
    assert count_words("hello -- world") == 2


def test_empty_string_counts_as_zero():
    assert count_words("") == 0


def test_unbracketed_number_counts_as_one_word():
    """Only a *bracketed* all-digit token is excluded -- a bare number is
    ordinary content.
    """

    assert count_words("12 items remained") == 3
