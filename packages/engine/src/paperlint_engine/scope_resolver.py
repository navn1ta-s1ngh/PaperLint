"""Resolves a rule's ``scope`` string against a parsed document.

A separate pipeline stage from both the rule spec and the checks that
consume its output (per the pipeline: Spec Loader -> Rule Registry ->
Scope Resolver -> Check Implementation -> Issue) -- a check should
never have to know how a scope name gets turned into nodes, and the
resolver should never have to know what a check does with them.
Checks never resolve their own nodes; this remains true in Phase 1C.

## Two scope kinds

**Structural scopes** -- a fixed, reserved vocabulary matched by node
*type*, not by section name:

- ``"document"`` -- every block in ``document.blocks``, *plus* every
  entry in ``document.references``. Widened in Phase 1C (it used to be
  blocks only): ``uncited_reference``/``undefined_citation`` need both
  in-text citation markers (paragraph text) and the reference list to
  cross-reference in the same pass, and a check only ever sees the
  result of *its own* rule's single scope -- there's nowhere else for
  the reference list to come from. This is why ``document`` scope may
  now include ``Reference`` nodes a caller expecting only ``Block``
  instances wouldn't have seen in Phase 1B.
- ``"body"`` -- ``Paragraph`` blocks only. Deliberately narrower than
  "everything but headings": figures, tables, and captions are
  structural, not running prose, so a check scanning for citation
  markers in body text (``citation_format``, and the paragraph half of
  ``uncited_reference``/``undefined_citation``) should never see a
  table cell or a caption. See those checks' docstrings for the
  false-positive risk this scoping choice narrows.
- ``"figure"`` / ``"table"`` -- every ``Figure``/``Table`` block.
- ``"reference"`` -- every entry in ``document.references`` (closes the
  Phase 1B gap: that list was previously unreachable through the
  resolver at all).

**Section scopes** -- anything not in the structural vocabulary above is
treated as a section name: a block is included if that name
(case-insensitive) is an **exact match** against one element of the
block's ``section_path`` -- not a substring, so a scope of
``"Introduction"`` does not also match a section path element of
"Introduction to the Method". This matches *any* element of the path,
not just the last one, so a scope of ``"methods"`` also matches
paragraphs under ``"Methods" > "Dataset"``, since "Dataset" content is
still semantically part of Methods. It also means the section's own
heading block is included (a heading's ``section_path`` includes
itself -- see ``parser/docx_parser.py``); see "Heading inclusion"
below for the convention this creates.

## No-match vs. unaddressable

A scope resolving to zero nodes -- a structural scope naming a real but
absent node type (a paper with no figures), or a section scope naming a
real but absent section -- is not an error. Both cases return an empty
list, and ``lint_tree`` turns that into a recorded ``scope_not_found``
skip rather than running a check against nothing (see that module: a
missing section must never masquerade as a violation of whatever *is*
there). There is no third "unaddressable" category to separately flag
at load time: the dispatch below is total by construction -- every
scope string is either one of the five reserved structural names or is
treated as a section name, and section names are inherently open
(user-authored, per document), so nothing here is ever a spec-authoring
typo the loader could catch without a document to check it against. See
``rules/loader.py`` for what *is* validated at load time (check names,
severity/engine values, field shapes) -- scope strings are not on that
list, deliberately.

## Heading inclusion

A section scope's own heading is always part of what it returns (see
above). Two ways to opt out of that, depending on what a check needs:

- Use the ``"body"`` structural scope instead of a section name, when a
  check wants plain paragraph text regardless of section --
  ``citation_format`` and friends do this.
- Call :func:`exclude_headings` on whatever :func:`resolve_scope`
  returned, when a check specifically needs a *section's* content minus
  its own heading (no check in this phase needs this combination, but
  the convention exists so the next one that does doesn't reinvent it).

``word_count`` (Phase 1B) predates this convention and filters
``Heading`` inline rather than calling ``exclude_headings`` -- left
as-is rather than rewritten for this phase, per instruction, but new
checks should prefer one of the two forms above over their own inline
``isinstance`` filter.
"""

from __future__ import annotations

from paperlint_engine.model.document import Block, Document, Figure, Heading, Paragraph, Table

_STRUCTURAL_SCOPES = {"document", "body", "figure", "table", "reference"}


def resolve_scope(document: Document, scope: str) -> list[Block]:
    target = scope.strip().lower()

    if target in _STRUCTURAL_SCOPES:
        return _resolve_structural(document, target)

    return [
        block
        for block in document.blocks
        if any(part.lower() == target for part in block.section_path)
    ]


def _resolve_structural(document: Document, target: str) -> list[Block]:
    if target == "document":
        return [*document.blocks, *document.references]
    if target == "body":
        return [block for block in document.blocks if isinstance(block, Paragraph)]
    if target == "figure":
        return [block for block in document.blocks if isinstance(block, Figure)]
    if target == "table":
        return [block for block in document.blocks if isinstance(block, Table)]
    if target == "reference":
        return list(document.references)
    raise AssertionError(f"unreachable: {target!r} not in _STRUCTURAL_SCOPES")


def exclude_headings(nodes: list[Block]) -> list[Block]:
    """Drop ``Heading`` nodes from an already-resolved scope's nodes.

    For a check that resolved a *section* scope (whose own heading is
    always included, see this module's docstring) and wants that
    section's content without judging the heading itself as part of it.
    """

    return [node for node in nodes if not isinstance(node, Heading)]
