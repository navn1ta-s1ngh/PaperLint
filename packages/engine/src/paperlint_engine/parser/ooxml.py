"""Low-level OOXML access, used only where python-docx doesn't expose what
the document model needs:

- true document order across paragraphs *and* tables (python-docx exposes
  ``document.paragraphs`` and ``document.tables`` as two separate flat
  lists, which loses their interleaving)
- embedded image relationships and drawing extents, which python-docx
  has no high-level API for at all

Every function here takes/returns python-docx objects or plain values --
nothing above this module touches ``lxml`` or a raw XML element
directly, keeping OOXML-specific logic in one place (spec §12).
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from docx.document import Document as DocxDocument
from docx.oxml.ns import qn
from docx.table import Table as DocxTable
from docx.text.paragraph import Paragraph as DocxParagraph
from docx.text.run import Run as DocxRun


def iter_block_items(document: DocxDocument) -> Iterator[DocxParagraph | DocxTable]:
    """Yield each top-level paragraph and table in the document body, in
    true document order. python-docx has no built-in for this -- it's the
    standard recipe for recovering order that ``document.paragraphs``/
    ``document.tables`` (two separate flat lists) discard.
    """

    body = document.element.body
    for child in body.iterchildren():
        if child.tag == qn("w:p"):
            yield DocxParagraph(child, document)
        elif child.tag == qn("w:tbl"):
            yield DocxTable(child, document)


@dataclass(slots=True)
class EmbeddedImage:
    relationship_id: str | None
    filename: str | None
    width_emu: int | None
    height_emu: int | None


def find_embedded_images(paragraph: DocxParagraph) -> list[EmbeddedImage]:
    """Every inline image anchored in this paragraph's runs, in run order.

    An image is represented in OOXML as a ``<w:drawing>`` inside a run,
    containing an ``<a:blip r:embed="rIdN">`` (the relationship to the
    actual image part) and, usually, a ``<wp:extent>`` giving its
    rendered size in EMUs. Both are read directly from the run's XML --
    python-docx exposes neither.
    """

    images: list[EmbeddedImage] = []
    for run in paragraph.runs:
        for blip in run._element.findall(".//" + qn("a:blip")):
            rel_id = blip.get(qn("r:embed"))
            images.append(
                EmbeddedImage(
                    relationship_id=rel_id,
                    filename=_resolve_image_filename(run, rel_id),
                    **_nearest_extent(run),
                )
            )
    return images


def _resolve_image_filename(run: DocxRun, relationship_id: str | None) -> str | None:
    if relationship_id is None:
        return None
    try:
        part = run.part.rels[relationship_id].target_part
    except KeyError:
        return None
    return str(part.partname).rsplit("/", 1)[-1]


def _nearest_extent(run: DocxRun) -> dict[str, int | None]:
    extents = run._element.findall(".//" + qn("wp:extent"))
    if not extents:
        return {"width_emu": None, "height_emu": None}
    extent = extents[0]
    cx, cy = extent.get("cx"), extent.get("cy")
    return {
        "width_emu": int(cx) if cx is not None else None,
        "height_emu": int(cy) if cy is not None else None,
    }


def run_color_hex(run: DocxRun) -> str | None:
    """The run's explicit RGB color as ``"RRGGBB"``, or ``None`` if it's
    unset or inherited (theme colors, no direct RGB) -- guards against
    python-docx raising when a color is present but not RGB-typed.
    """

    try:
        color = run.font.color
        if color is None or color.rgb is None:
            return None
        return str(color.rgb)
    except (AttributeError, KeyError):
        return None


def run_font_size_pt(run: DocxRun) -> float | None:
    size = run.font.size
    return size.pt if size is not None else None
