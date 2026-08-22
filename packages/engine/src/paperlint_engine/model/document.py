"""Structured document tree node types.

The parser (``paperlint_engine.parser``) converts a ``.docx`` file into a
flat, document-ordered sequence of blocks. This module defines the
shape of that sequence only -- it has no knowledge of how it is
produced.

Design note (Phase 1A): earlier scaffolding nested paragraphs inside a
``Section`` container. That's dropped in favor of a flat
``Document.blocks`` list where each block carries its own
``section_path`` -- OOXML has no native "section" container matching
Abstract/Introduction/Method boundaries; those are *inferred* from
heading order during parsing, so modeling them as an inferred attribute
on every block (rather than a container the parser has to build and
keep in sync) matches how the information actually arises. It also
matches the issue location model (spec §7.4) directly: an issue's
location is ``(block_id, paragraph_index, section_path)``, three flat
fields, not a path through a tree.

Block IDs are assigned during parsing, in document order, prefixed by
node type (``p-1``, ``heading-1``, ``figure-1``, ``caption-1``,
``table-1``, ``ref-1``). They are deterministic and stable within a
version, never across versions (spec §7.3) -- a re-upload is a fresh
parse and gets fresh IDs.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum


class CaptionPosition(str, Enum):
    """Where a caption sits relative to the figure or table it describes."""

    ABOVE = "above"
    BELOW = "below"


@dataclass(slots=True)
class Formatting:
    """Run-level formatting metadata.

    Kept lean on purpose -- extend with additional fields only when a
    concrete rule needs them (spec §7.2). Any attribute DOCX leaves
    unset (inherited from the paragraph's style rather than
    explicitly overridden on the run) is represented as
    ``None``/``False`` rather than guessed at.
    """

    font_family: str | None = None
    font_size_pt: float | None = None
    bold: bool = False
    italic: bool = False
    underline: bool = False
    color: str | None = None
    superscript: bool = False
    subscript: bool = False


@dataclass(slots=True)
class Run:
    """A formatting-contiguous span of text within a paragraph.

    DOCX stores formatting at the run level -- one paragraph can
    legitimately contain several different fonts and sizes, so
    formatting checks must be able to reason about runs individually.
    Runs are not independently addressable (no ``block_id``) -- they
    are only ever reached through their owning paragraph.
    """

    text: str
    formatting: Formatting


@dataclass(slots=True)
class Paragraph:
    """A body paragraph.

    ``alignment``/``line_spacing`` are paragraph-level properties (Phase
    2) -- unlike font/bold/italic, OOXML doesn't carry these per-run,
    only per-paragraph, so they live here rather than on ``Run``'s
    ``Formatting``. ``alignment`` is the lowercased enum name
    (``"center"``, ``"left"``, ``"right"``, ``"justify"``, ...) or
    ``None`` if unset (inherited from the paragraph's style).
    ``line_spacing`` is the multiplier form only (``1.0``/``1.5``/``2.0``
    for single/1.5/double spacing) -- OOXML can alternatively express
    line spacing as an exact measurement (e.g. "exactly 24pt"), which
    this field does not capture; see ``parser/docx_parser.py`` for why.
    """

    type: str = field(default="paragraph", init=False, repr=False)

    block_id: str
    text: str
    paragraph_index: int
    section_path: list[str]
    style: str | None = None
    alignment: str | None = None
    line_spacing: float | None = None
    runs: list[Run] = field(default_factory=list)


@dataclass(slots=True)
class Heading:
    """The heading text and level that opens a section."""

    type: str = field(default="heading", init=False, repr=False)

    block_id: str
    text: str
    level: int
    paragraph_index: int
    section_path: list[str]
    style: str | None = None


@dataclass(slots=True)
class Caption:
    """A caption, linked to the figure or table it describes.

    Detected heuristically (paragraph text pattern + proximity to a
    figure/table -- see the parser module docstring for the exact
    rule). ``target_block_id``/``target_type`` point at the figure or
    table this caption was matched to; ``position`` records which side
    of it the caption was found on.
    """

    type: str = field(default="caption", init=False, repr=False)

    block_id: str
    text: str
    paragraph_index: int
    section_path: list[str]
    target_block_id: str
    target_type: str
    position: CaptionPosition
    style: str | None = None


@dataclass(slots=True)
class Figure:
    """An embedded image, anchored at the paragraph that contains it.

    No computer vision -- only structural metadata OOXML exposes
    directly: the relationship ID used to resolve the image part, the
    resolved part's filename, and pixel/EMU dimensions from the
    drawing's ``<wp:extent>`` when present.

    ``figure_index`` (Phase 2) is this figure's 1-based position among
    figures in document order -- the same positional-counting pattern
    ``Table.table_index`` already used, filling a Phase 1A asymmetry
    where only tables had one. It's a position, not a parse of "Figure N"
    out of the caption text (which may not exist at all -- see
    ``caption_present``) -- ``cross_reference_present`` needs a number to
    look for in body text, and document order is the reliable source.
    """

    type: str = field(default="figure", init=False, repr=False)

    block_id: str
    figure_index: int
    paragraph_index: int
    section_path: list[str]
    relationship_id: str | None = None
    image_filename: str | None = None
    width_emu: int | None = None
    height_emu: int | None = None
    caption_block_id: str | None = None


@dataclass(slots=True)
class Table:
    """A table block.

    ``cells`` is a row-major grid of cell text. python-docx reports a
    merged cell once per grid position it spans (it does not collapse
    merges), so a merged region appears as repeated identical text
    across the cells it covers -- documented here since it's a real
    limitation, not an oversight.
    """

    type: str = field(default="table", init=False, repr=False)

    block_id: str
    table_index: int
    paragraph_index: int
    section_path: list[str]
    row_count: int
    column_count: int
    cells: list[list[str]]
    caption_block_id: str | None = None


@dataclass(slots=True)
class Reference:
    """A single parsed entry from the reference list.

    ``text`` is preserved verbatim (spec §11 -- later rules need the raw
    text to parse citation keys, years, authors etc.). No attempt is
    made here to parse structure out of it.
    """

    type: str = field(default="reference", init=False, repr=False)

    block_id: str
    text: str
    paragraph_index: int
    section_path: list[str]
    index: int | None = None


# Reference joined this union in Phase 1C: it lives in Document.references,
# not Document.blocks, but has the same node shape (block_id, text,
# paragraph_index, section_path) and needs to be addressable by the scope
# resolver's "reference"/"document" structural scopes (scope_resolver.py)
# alongside every other node type -- checks that cross-reference citations
# against the reference list need it typed as a node like any other.
Block = Heading | Paragraph | Figure | Caption | Table | Reference


@dataclass(slots=True)
class DocumentMetadata:
    """Document-level metadata. Every field beyond ``filename`` is optional
    and set to ``None`` rather than raising when DOCX core properties are
    absent -- most manuscripts don't have them filled in.
    """

    filename: str
    title: str | None = None
    author: str | None = None
    created: datetime | None = None
    modified: datetime | None = None
    paragraph_count: int = 0
    block_count: int = 0


@dataclass(slots=True)
class Document:
    """Root node: document metadata, the ordered block sequence, and the
    parsed reference list.
    """

    metadata: DocumentMetadata
    blocks: list[Block] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)

    def to_dict(self) -> dict:
        from paperlint_engine.model.serialize import to_dict

        return to_dict(self)
