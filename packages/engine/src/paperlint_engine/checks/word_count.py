"""``word_count`` -- the reference implementation of a check primitive.

Counts words across every paragraph in the section named by
``rule.scope`` and flags it if outside ``rule.params["min"]``/``["max"]``.
Implemented for real (unlike most of this scaffold) because it is the
simplest possible deterministic check and doubles as the worked example
for how a check reads its rule and walks the tree -- see
``packages/engine/tests/test_checks.py``.
"""

from __future__ import annotations

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import EngineSource, Issue, Severity
from paperlint_engine.model.document import Document
from paperlint_engine.model.location import BlockLocation
from paperlint_engine.rules.spec import Rule


@register_check("word_count")
def word_count(document: Document, rule: Rule) -> list[Issue]:
    section = next(
        (s for s in document.sections if s.section_path == rule.scope), None
    )
    if section is None:
        return []

    words = sum(len(p.text.split()) for p in section.paragraphs)
    min_words = rule.params.get("min")
    max_words = rule.params.get("max")

    in_range = (min_words is None or words >= min_words) and (
        max_words is None or words <= max_words
    )
    if in_range:
        return []

    anchor = section.paragraphs[0] if section.paragraphs else None
    location = BlockLocation(
        block_id=anchor.block_id if anchor else f"sec-{rule.scope}",
        paragraph_index=anchor.paragraph_index if anchor else -1,
        section_path=rule.scope,
    )
    return [
        Issue(
            rule_id=rule.id,
            severity=Severity(rule.severity),
            engine_source=EngineSource.DETERMINISTIC,
            location=location,
            message=f"{rule.message} (found {words} words)",
            source=rule.source,
        )
    ]
