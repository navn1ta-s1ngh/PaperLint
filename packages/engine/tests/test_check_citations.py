"""``uncited_reference`` and ``undefined_citation`` tests, on the same
document per the phase spec -- both checks share the citation-matching
logic built by ``checks/_citations.py``, so testing them together on
one real fixture is what actually exercises that sharing.

Both ``numeric`` and ``author_year`` styles are covered (Phase 2): the
numeric-only version of these checks silently false-positived on every
reference in an author-year document (Elsevier) -- see
``checks/_citations.py``'s docstring and the Phase 2 report for the
full story. ``test_author_year_style_*`` below is what would have
caught it.
"""

from __future__ import annotations

from pathlib import Path

from paperlint_engine.checks.uncited_reference import uncited_reference
from paperlint_engine.checks.undefined_citation import undefined_citation
from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.model.document import Document, DocumentMetadata, Paragraph, Reference
from paperlint_engine.parser import parse_docx
from paperlint_engine.rules.spec import Rule
from paperlint_engine.scope_resolver import resolve_scope

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _rule(check: str, style: str = "numeric") -> Rule:
    return Rule(
        id=f"TEST-{check.upper()}-001",
        scope="document",
        check=check,
        severity=Severity.WARNING,
        engine=RuleEngine.DETERMINISTIC,
        message=f"{check} check",
        source="test fixture",
        params={"style": style},
    )


# --------------------------------------------------------------------------
# Numeric style, on real IEEE fixtures
# --------------------------------------------------------------------------


def test_fully_cited_and_defined_document_produces_no_issues():
    document = parse_docx(FIXTURES_DIR / "ieee-valid.docx")
    nodes = resolve_scope(document, "document")

    assert uncited_reference(nodes, _rule("uncited_reference")) == []
    assert undefined_citation(nodes, _rule("undefined_citation")) == []


def test_uncited_reference_and_undefined_citation_on_the_same_document():
    """ieee-invalid.docx has both problems at once: reference [2] is
    never cited, and in-text citations [47]/[9] match no reference.
    """

    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    nodes = resolve_scope(document, "document")

    uncited_issues = uncited_reference(nodes, _rule("uncited_reference"))
    undefined_issues = undefined_citation(nodes, _rule("undefined_citation"))

    assert len(uncited_issues) == 1
    assert uncited_issues[0].metadata == {"reference_index": 2}

    assert {issue.metadata["citation_number"] for issue in undefined_issues} == {47, 9}


def test_uncited_reference_location_points_at_the_reference_entry():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    nodes = resolve_scope(document, "document")
    issues = uncited_reference(nodes, _rule("uncited_reference"))

    assert issues[0].location.block_id == "ref-2"


def test_undefined_citation_location_points_at_the_citing_paragraph():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    nodes = resolve_scope(document, "document")
    issues = undefined_citation(nodes, _rule("undefined_citation"))

    assert issues[0].location.section_path == "Related Work > Dataset Details"


# --------------------------------------------------------------------------
# Author-year style (Phase 2 fix)
# --------------------------------------------------------------------------


def _author_year_document(*, cited_reference_matches: bool) -> Document:
    citing_text = "Prior work (Smith, 2020) established this."
    reference_text = (
        "Smith, J. (2020). A paper. Journal."
        if cited_reference_matches
        else "Jones, A. (2019). An unrelated paper. Journal."
    )
    paragraph = Paragraph(
        block_id="p-1", text=citing_text, paragraph_index=0, section_path=["Introduction"]
    )
    reference = Reference(
        block_id="ref-1",
        text=reference_text,
        paragraph_index=5,
        section_path=["References"],
        index=1,
    )
    return Document(
        metadata=DocumentMetadata(filename="author-year.docx"),
        blocks=[paragraph],
        references=[reference],
    )


def test_author_year_style_matching_reference_produces_no_issues():
    """The exact case that was broken: a reference clearly cited via
    author-year style must not be flagged as uncited, and the citation
    must not be flagged as undefined.
    """

    document = _author_year_document(cited_reference_matches=True)
    nodes = resolve_scope(document, "document")

    assert uncited_reference(nodes, _rule("uncited_reference", "author_year")) == []
    assert undefined_citation(nodes, _rule("undefined_citation", "author_year")) == []


def test_author_year_style_non_matching_reference_is_uncited_and_undefined():
    document = _author_year_document(cited_reference_matches=False)
    nodes = resolve_scope(document, "document")

    uncited_issues = uncited_reference(nodes, _rule("uncited_reference", "author_year"))
    undefined_issues = undefined_citation(nodes, _rule("undefined_citation", "author_year"))

    assert len(uncited_issues) == 1
    assert uncited_issues[0].metadata == {"reference_index": 1}

    assert len(undefined_issues) == 1
    assert undefined_issues[0].metadata == {"citation_author": "smith", "citation_year": "2020"}
