"""``citation_order`` -- numbered citations must first appear in ascending
order (``[1]`` before ``[2]`` is cited for the first time, never after).

No ``style`` param, unlike ``citation_format``/``uncited_reference``:
"ascending order" is only meaningful for numeric citations at all --
author-year citations have no order to violate. A template using
author-year citations simply omits a ``citation_order`` rule from its
spec; that omission *is* how "not applicable" is expressed (spec §5.4:
data, not a Python branch on style).

Built on the same first-occurrence citation index
``checks/_citations.py`` provides (used by ``uncited_reference``/
``undefined_citation`` too) -- walking it in insertion order is exactly
"the order each number was first cited in the document", which is what
needs to be ascending. Resolved with ``scope: body`` (pure paragraph
text -- see ``scope_resolver.py`` and ``_citations.py``'s own
false-positive note on what counts as a citation marker).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from paperlint_engine.checks._citations import extract_in_text_citation_numbers
from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule


@register_check("citation_order")
def citation_order(nodes: list[Block], rule: Rule) -> list[Issue]:
    first_occurrence = extract_in_text_citation_numbers(nodes)  # insertion order == encounter order

    issues = []
    max_seen = 0
    for number, node in first_occurrence.items():
        if number < max_seen:
            issues.append(
                Issue(
                    rule_id=rule.id,
                    severity=rule.severity,
                    engine_source=rule.engine,
                    location=IssueLocation(
                        block_id=node.block_id,
                        paragraph_index=node.paragraph_index,
                        section_path=" > ".join(node.section_path),
                    ),
                    message=rule.message,
                    source=rule.source,
                    suggestion=None,
                    metadata={"citation_number": number, "expected_min": max_seen},
                )
            )
        else:
            max_seen = number

    return issues
