"""``caption_position`` -- flags a figure/table caption on the wrong side.

Not implemented yet: needs a parsed tree with figure/caption linkage
(Phase 1/2, spec §15, §7.1). Registered now so ``specs/*.yaml`` can
reference it -- see ``section_presence.py`` for why this is a stub
rather than an omission.
"""

from __future__ import annotations

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Document
from paperlint_engine.rules.spec import Rule


@register_check("caption_position")
def caption_position(document: Document, rule: Rule) -> list[Issue]:
    raise NotImplementedError("caption_position is Phase 2 work — see spec §15")
