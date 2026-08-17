"""``citation_match`` -- flags references never cited in text, or citations
missing from the reference list, in either direction (spec §8.1).

Not implemented yet (Phase 2/3, spec §15) -- deliberately the check most
likely to need rework once the Elsevier spec is added (author-year vs
numbered citations, spec §9.3). Registered now so ``specs/*.yaml`` can
reference it -- see ``section_presence.py`` for why this is a stub
rather than an omission.
"""

from __future__ import annotations

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Document
from paperlint_engine.rules.spec import Rule


@register_check("citation_match")
def citation_match(document: Document, rule: Rule) -> list[Issue]:
    raise NotImplementedError("citation_match is Phase 2/3 work — see spec §9.3, §15")
