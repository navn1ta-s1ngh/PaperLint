"""Scope resolver tests.

Structural-scope and section-name-matching tests run against a real
parsed fixture (spec §13.3's "test the parser, not a mock of it"
principle, applied here to the tree the resolver walks -- no hand-built
``Document`` for those). One test (exact vs. substring section
matching) hand-builds two minimal nodes instead, the same way
``test_checks.py`` hand-builds nodes for pure check-logic tests --
what's under test there is the resolver's own string comparison, not
anything the parser produces.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from paperlint_engine.model.document import (
    Document,
    DocumentMetadata,
    Figure,
    Heading,
    Paragraph,
    Reference,
    Table,
)
from paperlint_engine.parser import parse_docx
from paperlint_engine.scope_resolver import exclude_headings, resolve_scope

FIXTURES_DIR = Path(__file__).parent / "fixtures"


@pytest.fixture(scope="module")
def structured_paper():
    return parse_docx(FIXTURES_DIR / "structured-paper.docx")


# --------------------------------------------------------------------------
# Structural scopes
# --------------------------------------------------------------------------


def test_document_scope_returns_every_block_and_every_reference(structured_paper):
    nodes = resolve_scope(structured_paper, "document")

    assert nodes == [*structured_paper.blocks, *structured_paper.references]
    assert any(isinstance(n, Reference) for n in nodes)


def test_document_scope_is_case_insensitive(structured_paper):
    upper = resolve_scope(structured_paper, "DOCUMENT")
    lower = resolve_scope(structured_paper, "document")
    assert upper == lower


def test_body_scope_returns_paragraphs_only(structured_paper):
    nodes = resolve_scope(structured_paper, "body")

    assert nodes
    assert all(isinstance(n, Paragraph) for n in nodes)
    assert nodes == [b for b in structured_paper.blocks if isinstance(b, Paragraph)]


def test_figure_scope_returns_only_figures(structured_paper):
    nodes = resolve_scope(structured_paper, "figure")

    assert len(nodes) == 1
    assert all(isinstance(n, Figure) for n in nodes)


def test_table_scope_returns_only_tables(structured_paper):
    nodes = resolve_scope(structured_paper, "table")

    assert len(nodes) == 1
    assert all(isinstance(n, Table) for n in nodes)


def test_reference_scope_returns_document_references(structured_paper):
    nodes = resolve_scope(structured_paper, "reference")

    assert nodes == list(structured_paper.references)
    assert len(nodes) == 3


def test_structural_scope_with_no_matches_returns_empty_not_error():
    empty = Document(metadata=DocumentMetadata(filename="empty.docx"), blocks=[], references=[])
    assert resolve_scope(empty, "figure") == []
    assert resolve_scope(empty, "table") == []
    assert resolve_scope(empty, "reference") == []


# --------------------------------------------------------------------------
# Section-name scopes
# --------------------------------------------------------------------------


def test_single_matching_section_returns_its_blocks_in_order(structured_paper):
    nodes = resolve_scope(structured_paper, "abstract")

    assert len(nodes) == 2
    assert isinstance(nodes[0], Heading) and nodes[0].text == "Abstract"
    assert isinstance(nodes[1], Paragraph) and "small synthetic manuscript" in nodes[1].text


def test_section_matching_is_case_insensitive(structured_paper):
    canonical = resolve_scope(structured_paper, "abstract")
    assert resolve_scope(structured_paper, "ABSTRACT") == canonical
    assert resolve_scope(structured_paper, "AbStRaCt") == canonical


def test_section_matching_is_exact_not_substring():
    """A scope of "Introduction" must not also match a section path
    element of "Introduction to the Method" -- only real prefix-sharing
    section names could produce this false positive, so it's tested
    directly rather than hoped for.
    """

    decoy = Paragraph(
        block_id="p-1",
        text="unrelated content",
        paragraph_index=0,
        section_path=["Introduction to the Method"],
    )
    document = Document(
        metadata=DocumentMetadata(filename="decoy.docx"), blocks=[decoy], references=[]
    )

    assert resolve_scope(document, "Introduction") == []
    assert resolve_scope(document, "Introduction to the Method") == [decoy]


def test_scope_matches_nested_subsections_too(structured_paper):
    """ "2. Methods" should match not just its own heading but every block
    under its subsections ("2.1 Dataset", "2.2 Training") -- content
    nested under Methods is still part of Methods.
    """

    nodes = resolve_scope(structured_paper, "2. Methods")
    block_ids = [n.block_id for n in nodes]

    assert "heading-4" in block_ids  # "2. Methods" itself
    assert "heading-5" in block_ids  # "2.1 Dataset"
    assert "heading-6" in block_ids  # "2.2 Training"
    assert len(nodes) > 3  # headings plus their paragraphs/figure/table/captions


def test_scope_resolves_multiple_matching_blocks_in_document_order(structured_paper):
    nodes = resolve_scope(structured_paper, "2.2 Training")
    paragraph_indices = [n.paragraph_index for n in nodes]

    assert len(nodes) > 1
    assert paragraph_indices == sorted(paragraph_indices)


def test_unknown_section_scope_returns_empty_list(structured_paper):
    assert resolve_scope(structured_paper, "nonexistent-section-xyz") == []


def test_empty_document_blocks_do_not_error():
    empty = Document(metadata=DocumentMetadata(filename="empty.docx"), blocks=[], references=[])
    assert resolve_scope(empty, "abstract") == []
    assert resolve_scope(empty, "document") == []


# --------------------------------------------------------------------------
# exclude_headings
# --------------------------------------------------------------------------


def test_exclude_headings_drops_only_heading_nodes(structured_paper):
    nodes = resolve_scope(structured_paper, "abstract")
    assert any(isinstance(n, Heading) for n in nodes)

    filtered = exclude_headings(nodes)
    assert not any(isinstance(n, Heading) for n in filtered)
    assert len(filtered) == len(nodes) - 1
