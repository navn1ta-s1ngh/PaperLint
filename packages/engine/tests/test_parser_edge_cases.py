"""Parser edge-case coverage (Phase 2, item 2.0.e): document structures
the parser must not crash or miscount on, even though PaperLint makes no
claim to *understand* every one of them correctly -- the goal here is
"doesn't break," not "adds support for unusual Word features" (that
distinction matters: see ``test_cjk_sentence_with_no_spaces_counts_as_a_
single_token`` below, which documents a real limitation rather than
fixing it).

"No figures" and "no references" are already covered by the existing
``basic-document.docx`` (Phase 1A) rather than duplicated in the new
``edge-cases.docx`` fixture.
"""

from __future__ import annotations

from pathlib import Path

from paperlint_engine.checks.word_count import count_words
from paperlint_engine.model.document import Figure, Heading, Paragraph, Reference, Table
from paperlint_engine.parser import parse_docx

FIXTURES_DIR = Path(__file__).parent / "fixtures"


# --------------------------------------------------------------------------
# Empty paragraphs and empty sections
# --------------------------------------------------------------------------


def test_empty_paragraph_becomes_a_paragraph_block_with_empty_text():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    empty = [b for b in document.blocks if isinstance(b, Paragraph) and b.text == ""]
    assert len(empty) == 1


def test_heading_with_no_content_before_the_next_heading_does_not_crash():
    """The first "Introduction" heading has zero paragraphs before the
    second "Introduction" heading -- an empty section. Parsing must not
    raise, and both headings must still appear as distinct blocks.
    """

    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    intros = [b for b in document.blocks if isinstance(b, Heading) and b.text == "Introduction"]
    assert len(intros) == 2


# --------------------------------------------------------------------------
# Duplicate heading text at the same level
# --------------------------------------------------------------------------


def test_duplicate_heading_text_at_the_same_level_both_survive_as_distinct_blocks():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    intros = [b for b in document.blocks if isinstance(b, Heading) and b.text == "Introduction"]
    assert len(intros) == 2
    assert intros[0].block_id != intros[1].block_id
    assert intros[0].level == intros[1].level == 1


# --------------------------------------------------------------------------
# Unusual whitespace
# --------------------------------------------------------------------------


def test_tabs_between_words_are_preserved_not_collapsed():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    tabbed = next(b for b in document.blocks if isinstance(b, Paragraph) and "\t" in b.text)
    assert "Word1\tWord2\t" in tabbed.text


def test_non_breaking_spaces_between_words_are_preserved_mid_string():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    nbsp = next(b for b in document.blocks if isinstance(b, Paragraph) and "\xa0" in b.text)
    assert "Word1\xa0\xa0Word2" in nbsp.text


def test_repeated_internal_spaces_are_not_collapsed():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    repeated = next(
        b for b in document.blocks if isinstance(b, Paragraph) and "Word1     Word2" in b.text
    )
    assert "Word1     Word2" in repeated.text


def test_trailing_whitespace_is_stripped_from_paragraph_text():
    """The parser strips leading/trailing whitespace per paragraph
    (``docx_parser._extract_raw_items``) -- including non-breaking space,
    since ``str.isspace()`` (what ``str.strip()`` uses) is ``True`` for
    ``\\xa0`` too, not just ASCII space.
    """

    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    trailing = next(
        b
        for b in document.blocks
        if isinstance(b, Paragraph) and b.text.startswith("Trailing whitespace test")
    )
    assert trailing.text == "Trailing whitespace test"
    assert not trailing.text.endswith(" ")


# --------------------------------------------------------------------------
# Empty tables and tables with empty cells
# --------------------------------------------------------------------------


def test_single_empty_cell_table_parses_without_crashing():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    tables = [b for b in document.blocks if isinstance(b, Table)]
    single_cell = next(t for t in tables if t.row_count == 1 and t.column_count == 1)
    assert single_cell.cells == [[""]]


def test_table_with_every_cell_empty_preserves_the_grid_shape():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    tables = [b for b in document.blocks if isinstance(b, Table)]
    all_empty = next(t for t in tables if t.row_count == 2 and t.column_count == 2)
    assert all_empty.cells == [["", ""], ["", ""]]
    assert all(cell == "" for row in all_empty.cells for cell in row)


# --------------------------------------------------------------------------
# No figures / no references (existing basic-document.docx fixture)
# --------------------------------------------------------------------------


def test_document_with_no_figures_has_no_figure_blocks():
    document = parse_docx(FIXTURES_DIR / "basic-document.docx")
    assert not any(isinstance(b, Figure) for b in document.blocks)


def test_document_with_no_references_has_an_empty_reference_list():
    document = parse_docx(FIXTURES_DIR / "basic-document.docx")
    assert document.references == []


# --------------------------------------------------------------------------
# Multiple figures/tables in one section
# --------------------------------------------------------------------------


def test_multiple_figures_in_one_section_all_survive_with_distinct_ids_and_captions():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    figures = [
        b
        for b in document.blocks
        if isinstance(b, Figure) and b.section_path == ["Multiple Figures and Tables"]
    ]
    assert len(figures) == 2
    assert [f.figure_index for f in figures] == [1, 2]
    assert all(f.caption_block_id is not None for f in figures)
    assert figures[0].caption_block_id != figures[1].caption_block_id


def test_multiple_tables_in_one_section_all_survive_with_distinct_ids_and_captions():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    tables = [
        b
        for b in document.blocks
        if isinstance(b, Table) and b.section_path == ["Multiple Figures and Tables"]
    ]
    assert len(tables) == 2
    assert all(t.caption_block_id is not None for t in tables)
    assert tables[0].caption_block_id != tables[1].caption_block_id


# --------------------------------------------------------------------------
# Multiple violations within a single section (rule-engine, not parser --
# reuses the existing ieee-invalid.docx fixture's "Related Work" section,
# already known to trip several rules at once; see generate_fixtures.py)
# --------------------------------------------------------------------------


def test_multiple_violations_in_one_section_are_all_reported_independently():
    from paperlint_engine import lint_document, load_spec

    specs_dir = Path(__file__).resolve().parents[1] / "src" / "paperlint_engine" / "specs"
    spec = load_spec(specs_dir / "ieee-conference.yaml")
    result = lint_document(FIXTURES_DIR / "ieee-invalid.docx", spec)

    related_work_issues = [
        issue for issue in result.issues if issue.location.section_path.startswith("Related Work")
    ]
    # several distinct rules fire against blocks under "Related Work":
    # citation format, citation order, undefined citation (x2), heading
    # structure, font, size -- the point is that the engine doesn't dedupe
    # or short-circuit after the first hit in a section.
    assert len(related_work_issues) >= 4
    assert len({issue.rule_id for issue in related_work_issues}) >= 3


# --------------------------------------------------------------------------
# Unicode
# --------------------------------------------------------------------------


def test_accented_latin_survives_parsing_unmodified():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    para = next(b for b in document.blocks if isinstance(b, Paragraph) and "café" in b.text)
    assert "naïve" in para.text
    assert "résumé" in para.text
    assert "jalapeño" in para.text


def test_rtl_arabic_survives_parsing_unmodified():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    para = next(b for b in document.blocks if isinstance(b, Paragraph) and "مرحبا" in b.text)
    assert "بالعالم" in para.text


def test_emoji_survives_parsing_unmodified():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    para = next(b for b in document.blocks if isinstance(b, Paragraph) and "\U0001f680" in b.text)
    assert "\U0001f389" in para.text


def test_combining_character_sequence_survives_parsing_unmodified():
    """``e`` + a combining acute accent (U+0301) is two Unicode code
    points, not the single precomposed ``é`` (U+00E9) -- the parser must
    not normalize one into the other; it isn't asked to.
    """

    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    para = next(
        b for b in document.blocks if isinstance(b, Paragraph) and "Combining characters" in b.text
    )
    assert "éclair" in para.text


def test_cjk_sentence_with_no_spaces_counts_as_a_single_token():
    """Documented limitation, not a bug (see ``checks/word_count.py``'s
    "Space-delimited scripts only" section): tokenization is
    whitespace-splitting, so a whole space-less CJK sentence survives
    ``.split()`` as one token and counts as exactly one word, no matter
    how many characters or actual words it contains. Asserted directly
    against ``count_words`` (the exact function that has this behavior)
    rather than against the fixture, so the assertion states the rule
    plainly instead of depending on how many CJK characters happen to be
    in one paragraph of ``edge-cases.docx``.
    """

    assert count_words("你好世界，这是一个测试。") == 1
    assert count_words("你好 世界") == 2  # an ASCII space still splits normally


def test_document_containing_cjk_still_parses_and_counts_the_paragraph():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    para = next(b for b in document.blocks if isinstance(b, Paragraph) and "你好世界" in b.text)
    assert "这是一个测试" in para.text


# --------------------------------------------------------------------------
# References are still just Reference instances, never in Document.blocks
# --------------------------------------------------------------------------


def test_edge_case_document_has_no_references_section_and_empty_reference_list():
    document = parse_docx(FIXTURES_DIR / "edge-cases.docx")
    assert document.references == []
    assert not any(isinstance(b, Reference) for b in document.blocks)
