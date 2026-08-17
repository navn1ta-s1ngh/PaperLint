"""``section_presence`` -- flags a required section/heading that's missing.

Not implemented yet: this check needs a parsed tree to walk (Phase 1/2,
spec §15). Registered now so ``specs/*.yaml`` can reference it and the
rule/check-registry agreement test (``test_rules.py``) has something
real to check against.
"""

from __future__ import annotations

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Document
from paperlint_engine.rules.spec import Rule


@register_check("section_presence")
def section_presence(document: Document, rule: Rule) -> list[Issue]:
    raise NotImplementedError("section_presence is Phase 2 work — see spec §15")
