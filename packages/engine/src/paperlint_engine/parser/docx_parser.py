"""The DOCX parser: turns a ``.docx`` file into a
:class:`~paperlint_engine.model.document.Document`.

Uses ``python-docx`` for normal traversal (paragraphs, runs, tables,
core properties) and drops to raw OOXML (``paperlint_engine.parser.ooxml``)
only for the two things python-docx doesn't expose: true document order
across paragraphs *and* tables, and embedded image relationships.

## Classification pipeline

A single `<w:p>`/`<w:tbl>` body element becomes exactly one block, but
*which* block it becomes depends on its neighbors, so parsing happens in
passes rather than one single walk:

1. **Raw extraction** -- walk the body once, in true document order,
   producing a `_RawItem` per element: its text/style/runs (paragraphs),
   or row/column/cell data (tables), plus any embedded images found in
   it. Section paths are resolved here, by tracking a stack of open
   headings.
2. **Reference span** -- find a heading matching "References" /
   "Bibliography" / "Works Cited" (case-insensitive); every non-empty
   paragraph between it and the next same-or-higher-level heading (or
   end of document) is a reference entry, not a body paragraph.
3. **Caption matching** -- for every figure/table, check its immediate
   neighbor paragraph (next, then previous) for a "Figure N" / "Table N"
   text pattern. A match reclassifies that paragraph as a caption linked
   to the figure/table, instead of a body paragraph.
4. **Block ID assignment** -- now that every item's *final* kind is
   known, assign per-type sequential IDs (`p-1`, `heading-1`, `figure-1`,
   `caption-1`, `table-1`) in document order. This has to happen after
   steps 2-3: an item's kind can change what counter it draws from, and
   an above-caption (`Table 1` printed *before* the table) needs its
   target's ID to already exist even though the target appears later in
   the document.
5. **Materialization** -- build the actual `Document`/`Block` dataclass
   instances using the IDs and classifications above.

## Known limitations (documented, not silently absorbed)

- Caption detection is a text-pattern + adjacency heuristic, not
  guaranteed correct (spec §9: "do not pretend caption detection is
  perfect"). A figure/table with no adjacently-matching paragraph simply
  has no caption linked.
- A paragraph that mixes body text with an embedded image becomes a
  Figure block; any text sharing that paragraph is not separately
  preserved. Images are almost always alone in their own paragraph in
  practice.
- Merged table cells are not collapsed -- python-docx reports the same
  cell text at every grid position a merge spans.
- Heading detection relies on Word's built-in "Title"/"Heading N"
  paragraph styles. A document that uses manual bold-and-large-font
  paragraphs instead of real heading styles will not be recognized as
  having headings at all.
"""

from __future__ import annotations

import re
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import docx
from docx.opc.exceptions import PackageNotFoundError

from paperlint_engine.model.document import (
    Caption,
    CaptionPosition,
    Document,
    DocumentMetadata,
    Figure,
    Formatting,
    Heading,
    Paragraph,
    Reference,
    Run,
    Table,
)
from paperlint_engine.parser.exceptions import DocumentNotFoundError, InvalidDocxError
from paperlint_engine.parser.ooxml import (
    find_embedded_images,
    iter_block_items,
    run_color_hex,
    run_font_size_pt,
)

_HEADING_STYLE_RE = re.compile(r"^heading\s*(\d+)$", re.IGNORECASE)
_TITLE_STYLE_RE = re.compile(r"^title$", re.IGNORECASE)
_REFERENCES_HEADING_RE = re.compile(r"^(references|bibliography|works cited)\b", re.IGNORECASE)
_FIGURE_CAPTION_RE = re.compile(r"^(figure|fig\.?)\s*\d+", re.IGNORECASE)
_TABLE_CAPTION_RE = re.compile(r"^table\s*\d+", re.IGNORECASE)


def parse_docx(file_path: str | Path) -> Document:
    """Parse a ``.docx`` file into a structured :class:`Document` tree.

    Raises :class:`~paperlint_engine.parser.exceptions.DocumentNotFoundError`
    if ``file_path`` doesn't exist, or
    :class:`~paperlint_engine.parser.exceptions.InvalidDocxError` if it
    exists but isn't a readable ``.docx``. Any other failure is a real
    bug, not user-input error, and is left to propagate.
    """

    path = Path(file_path)
    if not path.exists():
        raise DocumentNotFoundError(f"no such file: {path}")
    if path.suffix.lower() != ".docx":
        raise InvalidDocxError(f"not a .docx file (wrong extension): {path}")

    try:
        docx_document = docx.Document(str(path))
    except (PackageNotFoundError, zipfile.BadZipFile, KeyError) as exc:
        raise InvalidDocxError(f"could not open {path} as a docx: {exc}") from exc

    raw_items, paragraph_element_count = _extract_raw_items(docx_document)
    reference_indices = _find_reference_span(raw_items)
    caption_of, captioned_by = _find_captions(raw_items, reference_indices)
    block_ids = _assign_block_ids(raw_items, reference_indices, caption_of)

    blocks, references = _materialize(
        raw_items, reference_indices, caption_of, captioned_by, block_ids
    )

    metadata = _extract_metadata(docx_document, path)
    metadata.paragraph_count = paragraph_element_count
    metadata.block_count = len(blocks)

    return Document(metadata=metadata, blocks=blocks, references=references)


# --------------------------------------------------------------------------
# Pass 1: raw extraction
# --------------------------------------------------------------------------


@dataclass(slots=True)
class _RawItem:
    kind: str  # "heading" | "paragraph" | "table" | "figure"
    paragraph_index: int
    section_path: list[str]
    text: str = ""
    style: str | None = None
    level: int = 0
    runs: list[Run] = field(default_factory=list)
    image_relationship_id: str | None = None
    image_filename: str | None = None
    image_width_emu: int | None = None
    image_height_emu: int | None = None
    table_row_count: int = 0
    table_column_count: int = 0
    table_cells: list[list[str]] = field(default_factory=list)
    alignment: str | None = None
    line_spacing: float | None = None


def _extract_raw_items(docx_document) -> tuple[list[_RawItem], int]:
    items: list[_RawItem] = []
    section_stack: list[tuple[int, str]] = []
    paragraph_element_count = 0

    for index, element in enumerate(iter_block_items(docx_document)):
        if hasattr(element, "rows"):  # a docx.table.Table
            items.append(_raw_table_item(element, index, _current_path(section_stack)))
            continue

        paragraph_element_count += 1
        style_name = _style_name(element)
        images = find_embedded_images(element)

        if images:
            for image in images:
                items.append(
                    _RawItem(
                        kind="figure",
                        paragraph_index=index,
                        section_path=_current_path(section_stack),
                        style=style_name,
                        image_relationship_id=image.relationship_id,
                        image_filename=image.filename,
                        image_width_emu=image.width_emu,
                        image_height_emu=image.height_emu,
                    )
                )
            continue

        level = _heading_level(style_name)
        text = element.text.strip()

        if level is not None:
            if level > 0:
                while section_stack and section_stack[-1][0] >= level:
                    section_stack.pop()
                section_stack.append((level, text))
            items.append(
                _RawItem(
                    kind="heading",
                    paragraph_index=index,
                    section_path=_current_path(section_stack) if level > 0 else [],
                    text=text,
                    style=style_name,
                    level=level,
                )
            )
            continue

        items.append(
            _RawItem(
                kind="paragraph",
                paragraph_index=index,
                section_path=_current_path(section_stack),
                text=text,
                style=style_name,
                runs=_extract_runs(element),
                alignment=_paragraph_alignment(element),
                line_spacing=_paragraph_line_spacing(element),
            )
        )

    return items, paragraph_element_count


def _current_path(section_stack: list[tuple[int, str]]) -> list[str]:
    return [text for _, text in section_stack]


def _style_name(paragraph) -> str | None:
    style = getattr(paragraph, "style", None)
    return getattr(style, "name", None) if style is not None else None


def _heading_level(style_name: str | None) -> int | None:
    if style_name is None:
        return None
    if _TITLE_STYLE_RE.match(style_name.strip()):
        return 0
    match = _HEADING_STYLE_RE.match(style_name.strip())
    return int(match.group(1)) if match else None


def _paragraph_alignment(paragraph) -> str | None:
    alignment = paragraph.alignment
    return alignment.name.lower() if alignment is not None else None


def _paragraph_line_spacing(paragraph) -> float | None:
    """The multiplier form only (``1.0``/``1.5``/``2.0``). OOXML can also
    express line spacing as an exact measurement (``line_spacing_rule ==
    EXACTLY``/``AT_LEAST``), where ``line_spacing`` is a ``Length``
    (effectively an int subtype), not a multiplier -- that form isn't
    captured here (returns ``None``) rather than silently reporting a
    number that means something different (points, not "times single
    spacing") under the same field name.
    """

    line_spacing = paragraph.paragraph_format.line_spacing
    return line_spacing if isinstance(line_spacing, float) else None


def _extract_runs(paragraph) -> list[Run]:
    runs = []
    for run in paragraph.runs:
        formatting = Formatting(
            font_family=run.font.name,
            font_size_pt=run_font_size_pt(run),
            bold=bool(run.bold),
            italic=bool(run.italic),
            underline=bool(run.underline),
            color=run_color_hex(run),
            superscript=bool(run.font.superscript),
            subscript=bool(run.font.subscript),
        )
        runs.append(Run(text=run.text, formatting=formatting))
    return runs


def _raw_table_item(table, index: int, section_path: list[str]) -> _RawItem:
    cells = [[cell.text for cell in row.cells] for row in table.rows]
    return _RawItem(
        kind="table",
        paragraph_index=index,
        section_path=section_path,
        table_row_count=len(table.rows),
        table_column_count=len(table.columns),
        table_cells=cells,
    )


# --------------------------------------------------------------------------
# Pass 2: reference span
# --------------------------------------------------------------------------


def _find_reference_span(raw_items: list[_RawItem]) -> set[int]:
    start = None
    heading_level = None
    for i, item in enumerate(raw_items):
        if item.kind == "heading" and _REFERENCES_HEADING_RE.match(item.text):
            start = i
            heading_level = item.level
            break
    if start is None:
        return set()
    assert heading_level is not None  # always set together with start, just above

    end = len(raw_items)
    for i in range(start + 1, len(raw_items)):
        item = raw_items[i]
        if item.kind == "heading" and item.level <= heading_level:
            end = i
            break

    return {
        i for i in range(start + 1, end) if raw_items[i].kind == "paragraph" and raw_items[i].text
    }


# --------------------------------------------------------------------------
# Pass 3: caption matching
# --------------------------------------------------------------------------


def _find_captions(
    raw_items: list[_RawItem], reference_indices: set[int]
) -> tuple[dict[int, tuple[int, CaptionPosition]], dict[int, int]]:
    caption_of: dict[int, tuple[int, CaptionPosition]] = {}
    captioned_by: dict[int, int] = {}

    def is_candidate(i: int) -> bool:
        return bool(
            0 <= i < len(raw_items)
            and raw_items[i].kind == "paragraph"
            and raw_items[i].text
            and i not in reference_indices
            and i not in caption_of
        )

    def pattern_for(target_kind: str) -> re.Pattern:
        return _FIGURE_CAPTION_RE if target_kind == "figure" else _TABLE_CAPTION_RE

    for target_index, item in enumerate(raw_items):
        if item.kind not in ("figure", "table"):
            continue
        pattern = pattern_for(item.kind)

        for neighbor_index, position in (
            (target_index + 1, CaptionPosition.BELOW),
            (target_index - 1, CaptionPosition.ABOVE),
        ):
            if is_candidate(neighbor_index) and pattern.match(raw_items[neighbor_index].text):
                caption_of[neighbor_index] = (target_index, position)
                captioned_by[target_index] = neighbor_index
                break

    return caption_of, captioned_by


# --------------------------------------------------------------------------
# Pass 4: block ID assignment
# --------------------------------------------------------------------------

_PREFIXES = {
    "heading": "heading",
    "paragraph": "p",
    "figure": "figure",
    "caption": "caption",
    "table": "table",
    "reference": "ref",
}


def _final_kind(index: int, item: _RawItem, reference_indices: set[int], caption_of: dict) -> str:
    if index in caption_of:
        return "caption"
    if index in reference_indices:
        return "reference"
    return item.kind


def _assign_block_ids(
    raw_items: list[_RawItem], reference_indices: set[int], caption_of: dict
) -> dict[int, str]:
    counters = dict.fromkeys(_PREFIXES, 0)
    block_ids: dict[int, str] = {}

    for index, item in enumerate(raw_items):
        kind = _final_kind(index, item, reference_indices, caption_of)
        counters[kind] += 1
        block_ids[index] = f"{_PREFIXES[kind]}-{counters[kind]}"

    return block_ids


def _linked_caption_id(
    index: int, captioned_by: dict[int, int], block_ids: dict[int, str]
) -> str | None:
    caption_index = captioned_by.get(index)
    return block_ids.get(caption_index) if caption_index is not None else None


# --------------------------------------------------------------------------
# Pass 5: materialization
# --------------------------------------------------------------------------


def _materialize(
    raw_items: list[_RawItem],
    reference_indices: set[int],
    caption_of: dict[int, tuple[int, CaptionPosition]],
    captioned_by: dict[int, int],
    block_ids: dict[int, str],
) -> tuple[list, list[Reference]]:
    blocks: list = []
    references: list[Reference] = []
    reference_index = 0

    for index, item in enumerate(raw_items):
        block_id = block_ids[index]

        if index in caption_of:
            target_index, position = caption_of[index]
            blocks.append(
                Caption(
                    block_id=block_id,
                    text=item.text,
                    paragraph_index=item.paragraph_index,
                    section_path=item.section_path,
                    style=item.style,
                    target_block_id=block_ids[target_index],
                    target_type=raw_items[target_index].kind,
                    position=position,
                )
            )
            continue

        if index in reference_indices:
            reference_index += 1
            references.append(
                Reference(
                    block_id=block_id,
                    text=item.text,
                    paragraph_index=item.paragraph_index,
                    section_path=item.section_path,
                    index=reference_index,
                )
            )
            continue

        if item.kind == "heading":
            blocks.append(
                Heading(
                    block_id=block_id,
                    text=item.text,
                    level=item.level,
                    paragraph_index=item.paragraph_index,
                    section_path=item.section_path,
                    style=item.style,
                )
            )
        elif item.kind == "figure":
            blocks.append(
                Figure(
                    block_id=block_id,
                    figure_index=sum(1 for b in blocks if isinstance(b, Figure)) + 1,
                    paragraph_index=item.paragraph_index,
                    section_path=item.section_path,
                    relationship_id=item.image_relationship_id,
                    image_filename=item.image_filename,
                    width_emu=item.image_width_emu,
                    height_emu=item.image_height_emu,
                    caption_block_id=_linked_caption_id(index, captioned_by, block_ids),
                )
            )
        elif item.kind == "table":
            blocks.append(
                Table(
                    block_id=block_id,
                    table_index=sum(1 for b in blocks if isinstance(b, Table)) + 1,
                    paragraph_index=item.paragraph_index,
                    section_path=item.section_path,
                    row_count=item.table_row_count,
                    column_count=item.table_column_count,
                    cells=item.table_cells,
                    caption_block_id=_linked_caption_id(index, captioned_by, block_ids),
                )
            )
        else:  # "paragraph"
            blocks.append(
                Paragraph(
                    block_id=block_id,
                    text=item.text,
                    paragraph_index=item.paragraph_index,
                    section_path=item.section_path,
                    style=item.style,
                    alignment=item.alignment,
                    line_spacing=item.line_spacing,
                    runs=item.runs,
                )
            )

    return blocks, references


# --------------------------------------------------------------------------
# Metadata
# --------------------------------------------------------------------------


def _extract_metadata(docx_document, path: Path) -> DocumentMetadata:
    props = docx_document.core_properties
    return DocumentMetadata(
        filename=path.name,
        title=_safe_prop(props, "title"),
        author=_safe_prop(props, "author"),
        created=_safe_prop(props, "created"),
        modified=_safe_prop(props, "modified"),
    )


def _safe_prop(core_properties, name: str):
    try:
        value = getattr(core_properties, name)
    except Exception:
        return None
    return value or None
