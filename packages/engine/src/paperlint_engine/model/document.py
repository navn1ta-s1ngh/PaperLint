"""Structured document tree node types.

The parser (``paperlint_engine.parser``) converts a ``.docx`` file into a
tree built from these node types. This module defines the shape of that
tree only -- it has no knowledge of how the tree is produced.

Block IDs are assigned during parsing, in document order, prefixed by
node type (``p-42``, ``h-7``, ``sec-3``, ``fig-3``, ``cap-3``, ``tbl-2``,
``ref-14``). They are deterministic and stable within a version, never
across versions.

This model is intentionally minimal -- it is designed to be extended
when a rule requires a concept it does not yet express, not to
anticipate every possible document structure in advance.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class CaptionPosition(str, Enum):
    """Where a caption sits relative to the figure or table it describes."""

    ABOVE = "above"
    BELOW = "below"


@dataclass(slots=True)
class Formatting:
    """Formatting metadata carried by a run or paragraph.

    Kept lean on purpose -- extend with additional fields only when a
    concrete rule needs them (spec §7.2).
    """

    font_family: str | None = None
    font_size_pt: float | None = None
    bold: bool = False
    italic: bool = False
    alignment: str | None = None
    spacing_pt: float | None = None


@dataclass(slots=True)
class Run:
    """A formatting-contiguous span of text within a paragraph.

    DOCX stores formatting at the run level -- one paragraph can
    legitimately contain several different fonts and sizes, so
    formatting checks must be able to reason about runs individually.
    """

    block_id: str
    text: str
    formatting: Formatting


@dataclass(slots=True)
class Paragraph:
    """A body paragraph."""

    block_id: str
    paragraph_index: int
    section_path: str
    text: str
    formatting: Formatting
    runs: list[Run] = field(default_factory=list)


@dataclass(slots=True)
class Heading:
    """The heading text and level that opens a section."""

    block_id: str
    paragraph_index: int
    section_path: str
    text: str
    level: int
    formatting: Formatting


@dataclass(slots=True)
class Caption:
    """A caption, linked to the figure or table it describes."""

    block_id: str
    paragraph_index: int
    section_path: str
    text: str
    formatting: Formatting
    target_block_id: str
    position: CaptionPosition


@dataclass(slots=True)
class Figure:
    """An embedded image or figure block."""

    block_id: str
    paragraph_index: int
    section_path: str
    caption: Caption | None = None


@dataclass(slots=True)
class Table:
    """A table block."""

    block_id: str
    paragraph_index: int
    section_path: str
    caption: Caption | None = None


@dataclass(slots=True)
class Reference:
    """A single parsed entry from the reference list."""

    block_id: str
    paragraph_index: int
    text: str
    citation_key: str


@dataclass(slots=True)
class Section:
    """A logical division of the document (Abstract, Introduction, Method...)."""

    section_path: str
    heading: Heading | None
    paragraphs: list[Paragraph] = field(default_factory=list)
    figures: list[Figure] = field(default_factory=list)
    tables: list[Table] = field(default_factory=list)


@dataclass(slots=True)
class Document:
    """Root node. Holds template metadata and the ordered section list."""

    source_path: str
    template_id: str
    sections: list[Section] = field(default_factory=list)
    references: list[Reference] = field(default_factory=list)
