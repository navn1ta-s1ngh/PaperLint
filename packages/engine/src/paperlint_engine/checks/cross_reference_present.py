"""``cross_reference_present`` -- flags a figure or table never referenced
in body text (e.g. "as shown in Fig. 3").

```yaml
params:
  target: figure       # figure | table
  patterns: ["Fig. {n}", "Figure {n}"]
```

Patterns are data, not hardcoded English: ``{n}`` is substituted with
the target's 1-based position among same-type figures/tables in
document order (``Figure.figure_index``/``Table.table_index``, Phase 1A
for tables, Phase 2 for figures -- see ``model/document.py``), and
matching is a case-insensitive substring search across the document's
paragraph text -- deliberately not a strict regex requiring a specific
surrounding punctuation/word-boundary shape, since cross-reference
phrasing varies too much to pin down further without risking missing
legitimate references.

Resolved with ``scope: document``: needs the ``Figure``/``Table`` nodes
being checked *and* the ``Paragraph`` nodes to search within, together.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Figure, Paragraph, Table
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule

_TARGET_TYPES: dict[str, type[Figure] | type[Table]] = {"figure": Figure, "table": Table}


@register_check("cross_reference_present")
def cross_reference_present(nodes: list[Block], rule: Rule) -> list[Issue]:
    target_name = rule.params["target"]
    patterns = rule.params["patterns"]
    target_cls = _TARGET_TYPES[target_name]

    body_text_lower = " ".join(n.text for n in nodes if isinstance(n, Paragraph)).lower()

    issues = []
    for block in nodes:
        if not isinstance(block, target_cls):
            continue

        # target_name/target_cls are correlated by construction (both come
        # from the same _TARGET_TYPES lookup), but figure_index/table_index
        # aren't a shared attribute of the Figure/Table union, so mypy can't
        # verify that correlation itself -- these two isinstance checks make
        # the already-true invariant explicit instead of asserting past it.
        if target_name == "figure":
            assert isinstance(block, Figure)
            number = block.figure_index
        else:
            assert isinstance(block, Table)
            number = block.table_index
        candidates = [pattern.format(n=number) for pattern in patterns]
        if any(candidate.lower() in body_text_lower for candidate in candidates):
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
                metadata={"target": target_name, "number": number, "expected_any_of": candidates},
            )
        )
    return issues
