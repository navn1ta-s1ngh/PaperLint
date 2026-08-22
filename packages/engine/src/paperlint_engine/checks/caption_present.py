"""``caption_present`` -- flags a figure or table with no caption at all.

Complements ``caption_position`` (Phase 1C), which only judges a
caption already known to exist. Without this check, a figure/table
missing its caption entirely passed every rule cleanly -- an IEEE
violation (a figure or table must be captioned) going undetected
purely because the check for "wrong side" and the check for "not there"
were conflated into one silent-if-absent condition. Split into two
checks rather than one, since "no caption" and "caption on the wrong
side" are different findings a spec author may want at different
severities.

One implementation, both targets (``params.target: figure | table``),
same as ``caption_position``. Resolved with ``scope: document`` for the
same reason: needs ``Figure``/``Table`` nodes together with the
``Caption`` nodes they may or may not link to.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Figure, Table
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule

_TARGET_TYPES: dict[str, type[Figure] | type[Table]] = {"figure": Figure, "table": Table}


@register_check("caption_present")
def caption_present(nodes: list[Block], rule: Rule) -> list[Issue]:
    target_name = rule.params["target"]
    target_cls = _TARGET_TYPES[target_name]

    issues = []
    for block in nodes:
        if not isinstance(block, target_cls) or block.caption_block_id is not None:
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
                metadata={"target": target_name},
            )
        )
    return issues
