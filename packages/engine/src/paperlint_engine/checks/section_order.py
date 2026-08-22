"""``section_order`` -- flags a section that appears out of the declared
relative order.

```yaml
params:
  order: [Abstract, Introduction, Related Work, Method, Results, Conclusion, References]
  mode: subsequence
```

``subsequence`` (the only mode implemented) means: among the headings
that *are* present, each one's position in ``order`` must be
non-decreasing as the document is read top to bottom. Sections absent
from the document entirely never trigger this check -- detecting an
absence is ``required_section``'s job (spec §5.4-adjacent: one document
defect, one issue, never two checks both complaining about the same
missing section from different angles).

Matches heading *text* case-insensitively against ``order`` entries;
only headings with ``level >= 1`` participate (the level-0 Title never
does -- see ``heading_structure`` for the same exclusion and why).
Resolved with ``scope: document``.

## Interaction with ``heading_numbering``

A document numbering its headings (``"I. Introduction"``) and a spec
declaring their conventional order (``order: [..., Introduction, ...]``)
are both ordinary, expected things for the same template to want at
once -- so before matching, a leading numbering-shaped prefix is
stripped the same conservative way ``heading_numbering`` recognizes one
(``checks/_headings.py``, shared with ``required_section`` for the same
reason -- see that module's docstring for the finding that made this
necessary). Plain ``"Introduction"`` (no numbering at all) still
matches too, since nothing gets stripped from it in the first place.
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


@register_check("section_order")
def section_order(nodes: list[Block], rule: Rule) -> list[Issue]:
    order = rule.params["order"]
    mode = rule.params.get("mode", "subsequence")
    if mode != "subsequence":
        raise NotImplementedError(f"section_order: mode {mode!r} is not implemented")

    position = {normalized_heading_text(name): i for i, name in enumerate(order)}
    headings = [n for n in nodes if isinstance(n, Heading) and n.level >= 1]

    issues = []
    max_seen = -1
    max_seen_name = None
    for heading in headings:
        idx = position.get(normalized_heading_text(heading.text))
        if idx is None:
            continue  # not one of the sections this rule cares about

        if idx < max_seen:
            issues.append(
                Issue(
                    rule_id=rule.id,
                    severity=rule.severity,
                    engine_source=rule.engine,
                    location=IssueLocation(
                        block_id=heading.block_id,
                        paragraph_index=heading.paragraph_index,
                        section_path=" > ".join(heading.section_path),
                    ),
                    message=rule.message,
                    source=rule.source,
                    suggestion=None,
                    metadata={
                        "section": heading.text,
                        "found_after": max_seen_name,
                        "expected_order": order,
                    },
                )
            )
        else:
            max_seen = idx
            max_seen_name = heading.text

    return issues
