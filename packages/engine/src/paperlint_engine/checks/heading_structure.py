"""``heading_structure`` -- flags a heading level skip: an H1 followed
directly by an H3 with no H2 in between.

Deliberately narrow. This checks *nesting depth* only -- it does not
validate a numbering scheme ("1.1" must follow "1", "2.1" must not
follow "1.3", etc.). Numbering-scheme validation needs to parse and
compare the numeral prefixes headings carry as plain text, which is a
meaningfully different (and more failure-prone -- prefixes are
inconsistent across templates and often absent entirely) piece of work
than comparing the ``level`` field Phase 1A already extracts reliably.
Deferred, not attempted here.

The level-0 ``Title`` heading (spec §7.1) never participates in skip
detection -- it isn't a numbered section and a document routinely goes
straight from Title to "1. Introduction" (H1) without that being a
skip of anything.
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


@register_check("heading_structure")
def heading_structure(nodes: list[Block], rule: Rule) -> list[Issue]:
    max_level_skip = int(rule.params.get("max_level_skip", 1))
    headings = [n for n in nodes if isinstance(n, Heading) and n.level >= 1]

    issues = []
    for previous, current in zip(headings, headings[1:]):
        skip = current.level - previous.level
        if skip > max_level_skip:
            issues.append(
                Issue(
                    rule_id=rule.id,
                    severity=rule.severity,
                    engine_source=rule.engine,
                    location=IssueLocation(
                        block_id=current.block_id,
                        paragraph_index=current.paragraph_index,
                        section_path=" > ".join(current.section_path),
                    ),
                    message=rule.message,
                    source=rule.source,
                    suggestion=None,
                    metadata={
                        "from_level": previous.level,
                        "to_level": current.level,
                        "max_level_skip": max_level_skip,
                    },
                )
            )
    return issues
