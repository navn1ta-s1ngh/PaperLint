"""``uncited_reference`` -- a reference in the reference list that is
never cited anywhere in the body text.

```yaml
params:
  style: numeric      # numeric | author_year
```

Resolved with ``scope: document`` (Phase 1C's widened definition:
``document.blocks`` *and* ``document.references`` together -- see
``scope_resolver.py``) because this check inherently needs both sides
at once: the reference list to enumerate, and the body text to search
for each reference's citation. ``style`` selects which of
``checks/_citations.py``'s two matching strategies to use -- see that
module's docstring for why a single numeric-only strategy was a real
bug once Elsevier (author-year) started using this check (Phase 2).

For ``style: numeric``, a reference's citation number is taken from its
own ``index`` field (its 1-based position in the parsed reference list
-- spec §11), not re-parsed from a leading ``"[1]"`` in its own text,
since not every reference list repeats the bracket number and the
list's own order is the more reliable signal.

**Zero references.** If the document has no references at all, this
check has nothing to enumerate and raises
``CheckSkipped(SkipReason.NO_REFERENCES)`` rather than silently
returning no issues -- a missing reference list is a real defect, just
not this check's to report (that's ``required_section``'s job); staying
silent here would make "no references parsed" indistinguishable from
"every reference was cited."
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


@register_check("uncited_reference")
def uncited_reference(nodes: list[Block], rule: Rule) -> list[Issue]:
    style = rule.params["style"]
    references = [n for n in nodes if isinstance(n, Reference)]
    if not references:
        raise CheckSkipped(SkipReason.NO_REFERENCES)

    if style == "numeric":
        cited_numbers = set(extract_in_text_citation_numbers(nodes))
        uncited = [r for r in references if r.index not in cited_numbers]
    elif style == "author_year":
        citations = extract_in_text_author_year_citations(nodes)
        uncited = [
            r
            for r in references
            if not any(
                reference_matches_author_year(r.text, surname, year) for surname, year in citations
            )
        ]
    else:
        raise NotImplementedError(f"uncited_reference: style {style!r} is not implemented")

    return [_issue(rule, reference) for reference in uncited]


def _issue(rule: Rule, reference: Reference) -> Issue:
    return Issue(
        rule_id=rule.id,
        severity=rule.severity,
        engine_source=rule.engine,
        location=IssueLocation(
            block_id=reference.block_id,
            paragraph_index=reference.paragraph_index,
            section_path=" > ".join(reference.section_path),
        ),
        message=rule.message,
        source=rule.source,
        suggestion=None,
        metadata={"reference_index": reference.index},
    )
