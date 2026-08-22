"""``undefined_citation`` -- an in-text citation with no matching
reference-list entry, e.g. ``[47]`` when the list only has 20 entries,
or ``(Smith, 2020)`` when no reference by Smith from 2020 exists.

```yaml
params:
  style: numeric      # numeric | author_year
```

The inverse of ``uncited_reference`` -- same ``scope: document``, same
``style``-selected matching strategy from ``checks/_citations.py``, run
in the other direction. See ``uncited_reference`` for why both checks
resolve the full document rather than a narrower scope, why ``style``
exists at all (a real bug found expanding the Elsevier spec, Phase 2),
and ``_citations.py`` for the false-positive/under-match risk neither
direction, in either style, can fully eliminate.

**Zero references**: same guard as ``uncited_reference``, for the same
reason -- with no references parsed at all, every citation in the body
would otherwise be flagged as undefined, turning "no reference list"
into dozens of misleading issues instead of the one real problem
(``required_section``'s to report).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from paperlint_engine.checks._citations import (
    extract_in_text_author_year_citations,
    extract_in_text_citation_numbers,
    reference_matches_author_year,
)
from paperlint_engine.checks.exceptions import CheckSkipped
from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.lint_result import SkipReason
from paperlint_engine.model.document import Reference
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule


@register_check("undefined_citation")
def undefined_citation(nodes: list[Block], rule: Rule) -> list[Issue]:
    style = rule.params["style"]
    references = [n for n in nodes if isinstance(n, Reference)]
    if not references:
        raise CheckSkipped(SkipReason.NO_REFERENCES)

    issues = []
    if style == "numeric":
        reference_numbers = {r.index for r in references}
        for number, node in extract_in_text_citation_numbers(nodes).items():
            if number not in reference_numbers:
                issues.append(_issue(rule, node, {"citation_number": number}))
    elif style == "author_year":
        for (surname, year), node in extract_in_text_author_year_citations(nodes).items():
            if not any(reference_matches_author_year(r.text, surname, year) for r in references):
                issues.append(
                    _issue(rule, node, {"citation_author": surname, "citation_year": year})
                )
    else:
        raise NotImplementedError(f"undefined_citation: style {style!r} is not implemented")

    return issues


def _issue(rule: Rule, node, metadata: dict) -> Issue:
    return Issue(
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
        metadata=metadata,
    )
