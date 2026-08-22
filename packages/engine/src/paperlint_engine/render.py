"""HTML serialization of a parsed :class:`Document` -- a structural
fragment a frontend can map lint issues onto via ``data-block-id``,
without the engine knowing anything about HTTP, React, or how the
fragment gets displayed.

    render_html(document) -> str

## Why this exists

``LintResult``'s issues carry a ``block_id``/``section_path`` location
(spec §7.4) but no rendered text to show a human next to it -- a
frontend needs *some* rendering of the document to scroll to and
highlight. This function is the engine's answer: a deterministic,
presentation-free HTML fragment where every element the parser
produced a block for carries that block's own ``block_id`` as
``data-block-id``, so ``[data-block-id="p-3"]`` in the DOM is always
the same node an issue's location names.

## What this is not

No CSS, no ``<style>``, no inline ``style="..."`` attributes, no
JavaScript, no ``<html>``/``<head>``/``<body>`` wrapper -- a fragment,
not a page. Presentation is entirely the frontend's job; this module
only emits structure and stays inside the same dependency boundary as
the rest of the engine (stdlib ``html.escape`` only, no new
dependency).

## Section nesting

The document model is flat (``Document.blocks``, each carrying its own
``section_path`` breadcrumb) rather than a tree of section containers
(see ``model/document.py`` for why) -- this function reconstructs
nesting for HTML purposes only, by walking blocks in document order and
opening/closing ``<section data-section-path="...">`` wrappers whenever
a block's ``section_path`` diverges from the currently open one,
finding the common prefix so a shared ancestor section is never closed
and reopened needlessly. A ``Heading``'s own ``section_path`` already
includes itself as the last element (see ``parser/docx_parser.py``), so
rendering one always opens its own new nested ``<section>`` first and
places the ``<hN>`` as that section's first child -- the standard
HTML5 sectioning-content pattern.

``Document.references`` is a separate list from ``Document.blocks``
(Phase 1A) but carries the same ``paragraph_index`` numbering space, so
it's merged in by that field to recover true document order rather than
appended after everything else.

## Figures, tables, and captions

A ``Caption`` block always has a real ``target_block_id`` (Phase 1A --
one is only ever created after a match, never left dangling). Rather
than render a caption as its own free-standing element in whatever
section it happens to share with its target, it's nested inside the
target's own ``<figure>`` (as ``<figcaption>``) or ``<table>`` (as
``<caption>``) element -- the standard HTML5 pairing for both -- and
skipped when the main walk reaches its own standalone document
position. A figure/table with no linked caption gets no
figcaption/caption element at all, honestly, rather than an empty one.
A caption therefore never gets its own ``data-block-id`` -- safe
because no check anchors an issue's ``location.block_id`` at a
caption's own id in the first place; both caption checks
(``caption_present``, ``caption_position``) anchor at the figure/table
instead, putting the caption's id only in ``metadata``.
The caption's recorded above/below ``position`` isn't reflected in
element order: a ``<table>``'s ``<caption>`` is only ever valid HTML as
the table's first child regardless of where the caption sat in the
source document, and a ``<figure>`` here has no image element for a
figcaption to be ordered relative to (see below) -- so there is nothing
for "above" vs. "below" to change about the markup either way.

No ``<img>`` tag is emitted for a ``Figure`` -- the parser extracts
only structural image metadata (a relationship id, a filename,
dimensions), never image bytes or a servable URL (no computer vision,
no asset pipeline), so there is nothing for a ``src`` to honestly point
at. The ``<figure>`` element still carries ``data-block-id`` and its
figcaption, if any; a frontend wanting to show the actual image needs
its own asset pipeline, out of scope here.

Table rows are rendered as plain ``<td>`` cells throughout, never
``<th>`` -- ``Table.cells`` is an undifferentiated grid (no header-row
flag on the model), so claiming the first row is a header would be a
guess this module doesn't make.

## Determinism

Same ``Document`` in, byte-identical string out -- no dict/set
iteration touches content ordering anywhere in this module, only the
already-deterministic ``blocks``/``references`` lists merged once by
``paragraph_index``. Locked by a golden-file test, same pattern as
``model.serialize.to_dict``'s JSON output.
"""

from __future__ import annotations

from html import escape
from typing import TYPE_CHECKING

from paperlint_engine.model.document import Caption, Figure, Heading, Paragraph, Reference, Table

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block, Document

_MAX_HEADING_TAG_LEVEL = 5  # heading.level 0..5 -> <h1>..<h6>; deeper clamps to <h6>


def render_html(document: Document) -> str:
    """The document's blocks (and references, merged in by
    ``paragraph_index``) as a structural HTML fragment. See the module
    docstring for the full contract.
    """

    ordered: list[Block] = sorted(
        [*document.blocks, *document.references], key=lambda block: block.paragraph_index
    )
    captions_by_target = {
        block.target_block_id: block for block in document.blocks if isinstance(block, Caption)
    }
    consumed_caption_ids = {caption.block_id for caption in captions_by_target.values()}

    lines: list[str] = []
    open_path: list[str] = []

    def close_to(depth: int) -> None:
        while len(open_path) > depth:
            lines.append("</section>")
            open_path.pop()

    def open_to(path: list[str]) -> None:
        for i in range(len(open_path), len(path)):
            attr = escape(" > ".join(path[: i + 1]), quote=True)
            lines.append(f'<section data-section-path="{attr}">')
            open_path.append(path[i])

    for block in ordered:
        if isinstance(block, Caption) and block.block_id in consumed_caption_ids:
            continue  # rendered nested inside its figure/table instead

        common = 0
        while (
            common < len(open_path)
            and common < len(block.section_path)
            and open_path[common] == block.section_path[common]
        ):
            common += 1
        close_to(common)
        open_to(block.section_path)

        lines.append(_render_block(block, captions_by_target.get(block.block_id)))

    close_to(0)
    return "\n".join(lines)


def _render_block(block: Block, caption: Caption | None) -> str:
    if isinstance(block, Heading):
        level = min(block.level + 1, _MAX_HEADING_TAG_LEVEL + 1)
        tag = f"h{level}"
        return f'<{tag} data-block-id="{block.block_id}">{escape(block.text)}</{tag}>'

    if isinstance(block, (Paragraph, Reference)):
        return f'<p data-block-id="{block.block_id}">{escape(block.text)}</p>'

    if isinstance(block, Figure):
        figcaption = f"<figcaption>{escape(caption.text)}</figcaption>" if caption else ""
        return f'<figure data-block-id="{block.block_id}">{figcaption}</figure>'

    if isinstance(block, Table):
        rows = "".join(
            "<tr>" + "".join(f"<td>{escape(cell)}</td>" for cell in row) + "</tr>"
            for row in block.cells
        )
        table_caption = f"<caption>{escape(caption.text)}</caption>" if caption else ""
        return f'<table data-block-id="{block.block_id}">{table_caption}{rows}</table>'

    raise TypeError(f"render_html: unrenderable block type {type(block).__name__!r}")
