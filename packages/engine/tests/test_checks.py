"""Unit tests for individual check primitives, run against hand-built
tree nodes rather than parser output.

This is deliberately narrower than spec §13.3's "test the parser, not a
mock of it" -- that rule governs rule-engine tests, which must prove the
parser can actually extract the structure a rule depends on. Here we're
testing a check's own logic (does word_count count correctly, does it
respect min/max) in isolation, the same way you'd unit test any pure
function. Once the parser exists, ``test_rules.py`` adds the golden-file
tests that exercise real fixtures end to end.
"""

from __future__ import annotations

from paperlint_engine.checks.word_count import word_count
from paperlint_engine.model.document import Document, Formatting, Paragraph, Section
from paperlint_engine.rules.spec import EngineKind, Rule


def _rule(**overrides) -> Rule:
    defaults = dict(
        id="TEST-WC-001",
        scope="abstract",
        check="word_count",
        severity="error",
        engine=EngineKind.DETERMINISTIC,
        message="abstract word count out of range",
        source="test fixture",
        params={"min": 2, "max": 4},
    )
    defaults.update(overrides)
    return Rule(**defaults)


def _document_with_abstract(text: str) -> Document:
    paragraph = Paragraph(
        block_id="p-1",
        paragraph_index=1,
        section_path="abstract",
        text=text,
        formatting=Formatting(),
    )
    section = Section(section_path="abstract", heading=None, paragraphs=[paragraph])
    return Document(source_path="in-memory", template_id="test", sections=[section])


def test_word_count_within_range_raises_nothing():
    document = _document_with_abstract("three word count")
    assert word_count(document, _rule()) == []


def test_word_count_below_minimum_raises_one_issue():
    document = _document_with_abstract("one")
    issues = word_count(document, _rule())

    assert len(issues) == 1
    assert issues[0].rule_id == "TEST-WC-001"
    assert issues[0].location.section_path == "abstract"
    assert issues[0].location.block_id == "p-1"


def test_word_count_above_maximum_raises_one_issue():
    document = _document_with_abstract("this is way more than four words")
    issues = word_count(document, _rule())

    assert len(issues) == 1


def test_word_count_missing_section_raises_nothing():
    document = _document_with_abstract("irrelevant")
    issues = word_count(document, _rule(scope="conclusion"))

    assert issues == []
