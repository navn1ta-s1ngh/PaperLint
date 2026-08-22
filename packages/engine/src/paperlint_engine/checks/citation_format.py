"""``citation_format`` -- flags an in-text citation that doesn't match the
template's declared style (``params.style: numeric | author_year``).

Both styles are implemented -- ``style`` is honoured from day one
rather than assuming bracketed numerals, specifically so the Elsevier
spec's ``author_year`` rule (spec §9.3's citation-model contrast between
IEEE and Elsevier) executes for real rather than landing as a
``check_not_implemented`` skip.

Resolved with ``scope: body`` -- ``Paragraph`` blocks only (see
``scope_resolver.py``). Tables, captions, and code-like content are
excluded on purpose: a caption ("See Table 2") or a table cell full of
bracketed indices is not running prose, and scanning it for citation
markers would manufacture false positives out of content this check
has no business judging.

**False-positive risk not eliminated by that scoping.** A bracketed
number in ordinary body prose that is *not* a citation -- a matrix
index (``A[1,2]``), an equation or footnote reference -- is
indistinguishable from a numeric citation marker by pattern alone.
There is no reliable way to tell these apart from the document tree
without semantic context OOXML does not carry (this is the same
limitation ``checks/_citations.py`` documents for the two checks that
share its regex).
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule

_NUMERIC_RE = re.compile(r"\[\s*\d+(?:\s*[-–,]\s*\d+)*\s*\]")
_AUTHOR_YEAR_RE = re.compile(
    r"\([A-Z][A-Za-z'-]+(?:\s+(?:et al\.?|&|and)\s+[A-Z][A-Za-z'-]+)?,?\s+(?:19|20)\d{2}[a-z]?\)"
)

_WRONG_PATTERN = {
    "numeric": (_AUTHOR_YEAR_RE, "author_year"),
    "author_year": (_NUMERIC_RE, "numeric"),
}


@register_check("citation_format")
def citation_format(nodes: list[Block], rule: Rule) -> list[Issue]:
    style = rule.params["style"]
    if style not in _WRONG_PATTERN:
        raise NotImplementedError(f"citation_format: style {style!r} is not implemented")

    wrong_pattern, wrong_style_name = _WRONG_PATTERN[style]

    issues = []
    for node in nodes:
        text = getattr(node, "text", "")
        for match in wrong_pattern.finditer(text):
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
                    metadata={
                        "found": match.group(0),
                        "found_style": wrong_style_name,
                        "expected_style": style,
                    },
                )
            )
    return issues
