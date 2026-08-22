"""``block_present`` -- flags a missing (or empty) document-level block
that isn't a section, e.g. the title.

Distinct from ``required_section``: a title isn't a section (nothing
has a ``section_path`` of ``["Title"]``) -- it's a single block the
parser represents as a level-0 ``Heading`` (spec §7.1, Phase 1A's
``Title`` style handling). ``params.role`` names which kind of block to
look for; only ``"title"`` is implemented this phase (the only role any
shipped spec uses -- see ``rules/loader.py``'s check-name validation and
1C.0.d's "no silent skip" requirement: this check itself is never a
stub, only unrecognized *roles* raise, and no shipped rule uses one).

Always resolved with ``scope: document``, for the same reason as
``required_section``: the block being looked for might not exist, and
a scope naming it directly would resolve to nothing and never reach
this check at all.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Heading
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule

_TITLE_LEVEL = 0


@register_check("block_present")
def block_present(nodes: list[Block], rule: Rule) -> list[Issue]:
    role = rule.params["role"]
    if role != "title":
        raise NotImplementedError(
            f"block_present: role {role!r} is not implemented — only 'title' is"
        )

    allow_empty = bool(rule.params.get("allow_empty", False))
    title = next((n for n in nodes if isinstance(n, Heading) and n.level == _TITLE_LEVEL), None)

    if title is None:
        anchor = nodes[0]
        return [_issue(rule, anchor, section_path="", reason="missing")]

    if not allow_empty and not title.text.strip():
        return [_issue(rule, title, section_path="", reason="empty")]

    return []


def _issue(rule: Rule, anchor: Block, *, section_path: str, reason: str) -> Issue:
    return Issue(
        rule_id=rule.id,
        severity=rule.severity,
        engine_source=rule.engine,
        location=IssueLocation(
            block_id=anchor.block_id,
            paragraph_index=anchor.paragraph_index,
            section_path=section_path,
        ),
        message=rule.message,
        source=rule.source,
        suggestion=None,
        metadata={"role": rule.params["role"], "reason": reason},
    )
