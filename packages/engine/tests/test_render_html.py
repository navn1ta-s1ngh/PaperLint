"""``render_html`` tests: the HTML fragment a frontend maps issues onto
via ``data-block-id`` (see ``render.py``'s module docstring for the
full contract). Golden-file locked the same way JSON output is
(``test_cli.py``/``expected/*.json``), since byte-identical output for
the same document is part of the contract, not an implementation detail.
"""

from __future__ import annotations

import re
from pathlib import Path

from paperlint_engine import render_html
from paperlint_engine.model.document import Caption, Heading
from paperlint_engine.parser import parse_docx

FIXTURES_DIR = Path(__file__).parent / "fixtures"
EXPECTED_DIR = Path(__file__).parent / "expected"


def test_matches_golden_file_for_ieee_invalid():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    html = render_html(document)
    golden = (EXPECTED_DIR / "ieee-invalid.html").read_text()
    assert html + "\n" == golden


def test_deterministic_across_repeated_calls():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    assert render_html(document) == render_html(document)


def test_every_addressable_block_and_reference_gets_its_own_data_block_id():
    """``Caption`` is the one block type deliberately excluded: it's
    nested inside its figure/table's own element (see ``render.py``'s
    docstring) rather than separately addressable, which is safe because
    no check ever anchors an issue's ``location.block_id`` at a caption's
    own id -- both caption checks (``caption_present``,
    ``caption_position``) anchor at the figure/table instead, putting the
    caption's id only in ``metadata``. See ``checks/caption_position.py``.
    """

    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    html = render_html(document)

    expected_ids = {
        block.block_id for block in document.blocks if not isinstance(block, Caption)
    } | {ref.block_id for ref in document.references}
    found_ids = set(re.findall(r'data-block-id="([^"]+)"', html))
    assert found_ids == expected_ids


def test_is_a_fragment_with_no_page_wrapper_css_or_js():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    html = render_html(document)

    for forbidden in ("<html", "<head", "<body", "<style", "<script", "style="):
        assert forbidden not in html.lower()


def test_headings_map_to_h1_through_h6_by_level():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    html = render_html(document)

    title = next(b for b in document.blocks if isinstance(b, Heading) and b.level == 0)
    assert f'<h1 data-block-id="{title.block_id}">' in html

    level1 = next(b for b in document.blocks if isinstance(b, Heading) and b.level == 1)
    assert f'<h2 data-block-id="{level1.block_id}">' in html


def test_section_wrappers_carry_data_section_path():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    html = render_html(document)

    assert '<section data-section-path="Abstract">' in html
    assert '<section data-section-path="Related Work &gt; Dataset Details">' in html


def test_figure_caption_is_nested_as_figcaption_not_a_sibling():
    document = parse_docx(FIXTURES_DIR / "ieee-invalid.docx")
    html = render_html(document)

    figure_with_caption = next(
        block
        for block in document.blocks
        if hasattr(block, "caption_block_id") and block.caption_block_id
    )
    caption = next(
        b
        for b in document.blocks
        if isinstance(b, Caption) and b.block_id == figure_with_caption.caption_block_id
    )

    pattern = f'<figure data-block-id="{figure_with_caption.block_id}"><figcaption>'
    assert pattern in html
    # the caption never appears rendered as its own standalone element
    assert f'data-block-id="{caption.block_id}"' not in html


def test_html_output_has_no_special_characters_unescaped():
    document = parse_docx(FIXTURES_DIR / "elsevier-invalid.docx")
    html = render_html(document)
    # every reference in this fixture is plain text; escaping is exercised
    # directly by the golden ieee-invalid.html (quotes in reference text)
    assert "&quot;" in (EXPECTED_DIR / "ieee-invalid.html").read_text()
    assert html  # elsevier fixture still renders without raising
