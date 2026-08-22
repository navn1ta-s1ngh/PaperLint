"""Parser tests (Phase 1A).

Per spec §13.3, these exercise the real parser against real ``.docx``
fixtures in ``tests/fixtures/`` -- nothing here is built from a
hand-written dictionary standing in for parser output. See
``tests/fixtures/README.md`` for exactly what each fixture contains and
why.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from paperlint_engine.model.document import Caption, Figure, Heading, Paragraph, Table
from paperlint_engine.parser import DocumentNotFoundError, InvalidDocxError, parse_docx

FIXTURES_DIR = Path(__file__).parent / "fixtures"
BASIC_DOCUMENT = FIXTURES_DIR / "basic-document.docx"
STRUCTURED_PAPER = FIXTURES_DIR / "structured-paper.docx"


@pytest.fixture
def basic_document():
    return parse_docx(BASIC_DOCUMENT)


@pytest.fixture
def structured_paper():
    return parse_docx(STRUCTURED_PAPER)


# --------------------------------------------------------------------------
# Basic parsing
# --------------------------------------------------------------------------


def test_basic_document_loads(basic_document):
    assert basic_document.metadata.filename == "basic-document.docx"


def test_paragraph_order_and_text_preserved(basic_document):
    texts = [b.text for b in basic_document.blocks]
    assert texts == [
        "Notes on a Short Test Document",
        "Overview",
        "This document exists only to exercise the parser's baseline path: "
        "a title, a single heading, and two ordinary paragraphs.",
        "It intentionally contains no figures, tables, or references.",
    ]


def test_stable_block_ids_are_generated(basic_document):
    ids = [b.block_id for b in basic_document.blocks]
    assert ids == ["heading-1", "heading-2", "p-1", "p-2"]


def test_metadata_counts(basic_document):
    assert basic_document.metadata.paragraph_count == 4
    assert basic_document.metadata.block_count == 4


# --------------------------------------------------------------------------
# Headings and sections
# --------------------------------------------------------------------------


def test_headings_are_detected_with_correct_levels(structured_paper):
    headings = [b for b in structured_paper.blocks if isinstance(b, Heading)]
    levels = {h.text: h.level for h in headings}

    assert levels["A Study of Synthetic Fixtures for Deterministic Parsing"] == 0
    assert levels["Abstract"] == 1
    assert levels["1. Introduction"] == 1
    assert levels["2. Methods"] == 1
    assert levels["2.1 Dataset"] == 2
    assert levels["2.2 Training"] == 2
    assert levels["References"] == 1


def test_section_paths_reflect_heading_nesting(structured_paper):
    by_id = {b.block_id: b for b in structured_paper.blocks}

    # Title does not establish a section of its own.
    assert by_id["heading-1"].section_path == []
    assert by_id["heading-2"].section_path == ["Abstract"]

    dataset_paragraph = next(
        b
        for b in structured_paper.blocks
        if isinstance(b, Paragraph) and "dataset section" in b.text
    )
    assert dataset_paragraph.section_path == ["2. Methods", "2.1 Dataset"]

    training_paragraph = next(
        b
        for b in structured_paper.blocks
        if isinstance(b, Paragraph) and "training section" in b.text
    )
    assert training_paragraph.section_path == ["2. Methods", "2.2 Training"]


# --------------------------------------------------------------------------
# Runs
# --------------------------------------------------------------------------


def test_run_text_concatenates_to_paragraph_text(structured_paper):
    intro = next(
        b
        for b in structured_paper.blocks
        if isinstance(b, Paragraph) and b.text.startswith("This introduction")
    )
    assert "".join(run.text for run in intro.runs) == intro.text


def test_bold_and_italic_runs_are_flagged(structured_paper):
    intro = next(
        b
        for b in structured_paper.blocks
        if isinstance(b, Paragraph) and b.text.startswith("This introduction")
    )
    runs_by_text = {run.text: run for run in intro.runs}

    assert runs_by_text["bold"].formatting.bold is True
    assert runs_by_text["bold"].formatting.italic is False
    assert runs_by_text["italic"].formatting.italic is True
    assert runs_by_text["italic"].formatting.bold is False
    assert runs_by_text["This introduction contains a "].formatting.bold is False


# --------------------------------------------------------------------------
# Figures
# --------------------------------------------------------------------------


def test_embedded_image_is_detected_as_a_figure(structured_paper):
    figures = [b for b in structured_paper.blocks if isinstance(b, Figure)]

    assert len(figures) == 1
    figure = figures[0]
    assert figure.block_id == "figure-1"
    assert figure.relationship_id is not None
    assert figure.image_filename == "image1.png"
    assert figure.width_emu is not None and figure.width_emu > 0
    assert figure.height_emu is not None and figure.height_emu > 0


def test_figure_location_is_preserved(structured_paper):
    figure = next(b for b in structured_paper.blocks if isinstance(b, Figure))
    assert figure.section_path == ["2. Methods", "2.2 Training"]


# --------------------------------------------------------------------------
# Captions
# --------------------------------------------------------------------------


def test_captions_are_detected_and_linked_to_their_target(structured_paper):
    captions = [b for b in structured_paper.blocks if isinstance(b, Caption)]
    assert len(captions) == 2

    figure_caption = next(c for c in captions if c.target_type == "figure")
    assert figure_caption.text == "Figure 1: Training loss over epochs."
    assert figure_caption.position == "below"

    table_caption = next(c for c in captions if c.target_type == "table")
    assert table_caption.text == "Table 1: Hyperparameters used in training."
    assert table_caption.position == "above"


def test_figure_and_table_link_back_to_their_caption(structured_paper):
    figure = next(b for b in structured_paper.blocks if isinstance(b, Figure))
    table = next(b for b in structured_paper.blocks if isinstance(b, Table))
    captions_by_id = {c.block_id: c for c in structured_paper.blocks if isinstance(c, Caption)}

    assert captions_by_id[figure.caption_block_id].target_block_id == figure.block_id
    assert captions_by_id[table.caption_block_id].target_block_id == table.block_id


def test_caption_ordering_relative_to_figure_is_preserved(structured_paper):
    """The figure's caption is below it (appears later in blocks[]); the
    table's caption is above it (appears earlier) -- exactly as authored
    in the fixture, and exactly what a future caption_position rule
    needs to tell the two cases apart.
    """

    ids = [b.block_id for b in structured_paper.blocks]
    figure = next(b for b in structured_paper.blocks if isinstance(b, Figure))
    table = next(b for b in structured_paper.blocks if isinstance(b, Table))

    assert ids.index(figure.caption_block_id) > ids.index(figure.block_id)
    assert ids.index(table.caption_block_id) < ids.index(table.block_id)


# --------------------------------------------------------------------------
# Tables
# --------------------------------------------------------------------------


def test_table_is_detected_with_correct_dimensions(structured_paper):
    tables = [b for b in structured_paper.blocks if isinstance(b, Table)]

    assert len(tables) == 1
    table = tables[0]
    assert table.row_count == 3
    assert table.column_count == 3


def test_table_cell_text_is_preserved(structured_paper):
    table = next(b for b in structured_paper.blocks if isinstance(b, Table))

    assert table.cells[0] == ["Hyperparameter", "Value", "Notes"]
    assert table.cells[1] == ["Learning rate", "0.001", "constant"]
    assert table.cells[2] == ["Batch size", "32", "fixed"]


# --------------------------------------------------------------------------
# References
# --------------------------------------------------------------------------


def test_reference_section_is_detected(structured_paper):
    assert len(structured_paper.references) == 3


def test_reference_text_and_order_preserved(structured_paper):
    texts = [r.text for r in structured_paper.references]

    assert texts[0].startswith("[1] A. Author,")
    assert texts[1].startswith("[2] B. Writer and C. Coauthor,")
    assert texts[2].startswith("[3] D. Contributor,")
    assert [r.index for r in structured_paper.references] == [1, 2, 3]


def test_reference_paragraphs_are_not_also_body_paragraphs(structured_paper):
    """A reference entry is either a Reference or a Paragraph, never both --
    otherwise the same text would be double-counted by anything walking
    blocks[].
    """

    body_texts = {b.text for b in structured_paper.blocks if isinstance(b, Paragraph)}
    reference_texts = {r.text for r in structured_paper.references}

    assert body_texts.isdisjoint(reference_texts)


# --------------------------------------------------------------------------
# Serialization
# --------------------------------------------------------------------------


def test_document_serializes_to_json_round_trip(structured_paper):
    data = structured_paper.to_dict()
    round_tripped = json.loads(json.dumps(data))

    assert round_tripped == data


def test_serialized_output_contains_only_json_primitives(structured_paper):
    def assert_json_safe(value):
        if isinstance(value, dict):
            for v in value.values():
                assert_json_safe(v)
        elif isinstance(value, list):
            for v in value:
                assert_json_safe(v)
        else:
            assert value is None or isinstance(value, (str, int, float, bool)), (
                f"non-JSON-primitive leaked into serialized output: {value!r} ({type(value)})"
            )

    assert_json_safe(structured_paper.to_dict())


# --------------------------------------------------------------------------
# Determinism
# --------------------------------------------------------------------------


def test_parsing_is_deterministic():
    first = parse_docx(STRUCTURED_PAPER)
    second = parse_docx(STRUCTURED_PAPER)

    assert first.to_dict() == second.to_dict()


def test_block_ids_do_not_change_between_parses():
    first_ids = [b.block_id for b in parse_docx(STRUCTURED_PAPER).blocks]
    second_ids = [b.block_id for b in parse_docx(STRUCTURED_PAPER).blocks]

    assert first_ids == second_ids


# --------------------------------------------------------------------------
# Error handling
# --------------------------------------------------------------------------


def test_nonexistent_file_raises_clear_error():
    with pytest.raises(DocumentNotFoundError):
        parse_docx(FIXTURES_DIR / "does-not-exist.docx")


def test_wrong_extension_raises_clear_error(tmp_path):
    text_file = tmp_path / "manuscript.txt"
    text_file.write_text("not a docx")

    with pytest.raises(InvalidDocxError):
        parse_docx(text_file)


def test_corrupted_docx_raises_clear_error(tmp_path):
    fake_docx = tmp_path / "corrupted.docx"
    fake_docx.write_bytes(b"this is not a valid zip/docx payload")

    with pytest.raises(InvalidDocxError):
        parse_docx(fake_docx)
