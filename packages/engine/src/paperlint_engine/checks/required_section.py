"""``required_section`` -- flags a named section that is missing, or
present but empty.

One parameterized check covers what would otherwise be
``abstract_present``, ``conclusion_present``, ``references_present``,
and so on as separate implementations -- the section name is data
(``params.section``), never a template-specific branch in this module
(spec §5.4: rules are data, never Python code).

Always resolved with ``scope: document`` (never a section-name scope
naming the section itself) -- if the section doesn't exist, a
section-name scope for it would resolve to nothing and ``lint_tree``
would record ``scope_not_found`` and never call this check at all,
which is exactly backwards for a check whose entire job is detecting
absence. Getting the whole document instead means presence/absence is
this check's own decision to make, not the resolver's.

**Numbered headings (Phase 2 finding).** A document numbering its
headings (``heading_numbering``, e.g. ``"I. Introduction"``) broke this
check's exact-text match: ``params.section: "Introduction"`` no longer
matched, so a present, correctly-written section was reported *missing*.
Fixed the same way ``section_order`` was -- normalizing a leading
numbering-shaped prefix before comparing (``checks/_headings.py``, see
its docstring for the full story), applied to both the heading-presence
check and the "does this section have content" check below (content is
found via each block's ``section_path``, which carries the same
numbered heading text).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from paperlint_engine.checks._headings import normalized_heading_text
from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Heading
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule


@register_check("required_section")
def required_section(nodes: list[Block], rule: Rule) -> list[Issue]:
    target = normalized_heading_text(rule.params["section"])
    allow_empty = bool(rule.params.get("allow_empty", False))

    heading = next(
        (n for n in nodes if isinstance(n, Heading) and normalized_heading_text(n.text) == target),
        None,
    )

    if heading is None:
        # No node truly "belongs to" a section that doesn't exist -- anchor
        # at the last node in document order (append-a-notice semantics)
        # but report *that node's own* section_path, not the missing
        # section's name, so block_id and section_path never describe two
        # different places. Which section is missing is already in
        # metadata; section_path here is honestly "where the anchor is",
        # per IssueLocation's contract (model/location.py).
        anchor = nodes[-1]
        return [_issue(rule, anchor, reason="missing")]

    if allow_empty:
        return []

    has_content = any(
        not isinstance(n, Heading)
        and any(normalized_heading_text(part) == target for part in n.section_path)
        for n in nodes
    )
    if has_content:
        return []

    return [_issue(rule, heading, reason="empty")]


def _issue(rule: Rule, anchor: Block, *, reason: str) -> Issue:
    return Issue(
        rule_id=rule.id,
        severity=rule.severity,
        engine_source=rule.engine,
        location=IssueLocation(
            block_id=anchor.block_id,
            paragraph_index=anchor.paragraph_index,
            section_path=" > ".join(anchor.section_path),
        ),
        message=rule.message,
        source=rule.source,
        suggestion=None,
        metadata={"section": rule.params["section"], "reason": reason},
    )
