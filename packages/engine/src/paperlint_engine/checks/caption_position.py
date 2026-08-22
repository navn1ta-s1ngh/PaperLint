"""``caption_position`` -- flags a figure/table caption on the wrong side.

One implementation, both targets (``params.target: figure | table``) --
never a separate ``table_caption_position`` module, since the only
difference between the two is which node type to filter for.

Uses the caption/target linkage Phase 1A already records directly:
``Figure.caption_block_id``/``Table.caption_block_id`` point at a
``Caption`` block, and ``Caption.position`` is an explicit
``CaptionPosition.ABOVE``/``BELOW`` set during parsing from real
document structure (see ``parser/docx_parser.py``'s caption-matching
pass) -- never inferred here from paragraph adjacency, which would
break the moment a blank paragraph or a stray note sat between a figure
and its caption. If Phase 1A did not already carry this information,
this check could not be implemented without guessing; it does, so it
is.

Only flags a *wrong-side* caption. A figure/table with no linked
caption at all is silently skipped here -- that's ``caption_present``'s
finding (Phase 2), a different check, not this one.

Resolved with ``scope: document``: this check needs ``Figure``/``Table``
nodes *and* the ``Caption`` nodes they link to, together, to resolve
``caption_block_id`` -> ``Caption.position``. A structural ``figure``/
``table`` scope alone would return only the targets, not the captions
needed to look up their position.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Caption, Figure, Table
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule

_TARGET_TYPES: dict[str, type[Figure] | type[Table]] = {"figure": Figure, "table": Table}


@register_check("caption_position")
def caption_position(nodes: list[Block], rule: Rule) -> list[Issue]:
    target_name = rule.params["target"]
    required_position = rule.params["position"]
    target_cls = _TARGET_TYPES[target_name]

    captions_by_id = {n.block_id: n for n in nodes if isinstance(n, Caption)}

    issues = []
    for block in nodes:
        if not isinstance(block, target_cls) or block.caption_block_id is None:
            continue

        caption = captions_by_id.get(block.caption_block_id)
        if caption is None or caption.position.value == required_position:
            continue

        issues.append(
            Issue(
                rule_id=rule.id,
                severity=rule.severity,
                engine_source=rule.engine,
                location=IssueLocation(
                    block_id=block.block_id,
                    paragraph_index=block.paragraph_index,
                    section_path=" > ".join(block.section_path),
                ),
                message=rule.message,
                source=rule.source,
                suggestion=None,
                metadata={
                    "target": target_name,
                    "caption_block_id": caption.block_id,
                    "found_position": caption.position.value,
                    "required_position": required_position,
                },
            )
        )
    return issues
