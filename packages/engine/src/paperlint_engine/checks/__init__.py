"""Check primitives and the registry that maps rule spec names to them.

Importing this package registers every built-in deterministic check as
a side effect, so ``paperlint_engine.rules`` can resolve a rule's
``check:`` name without each caller having to import checks
individually. LLM-judgment checks are registered the same way from
``paperlint_engine.llm`` instead -- this package contains only
deterministic checks (spec §8.3, 1C.0.c): a structural guarantee, not a
naming convention.
"""

from paperlint_engine.checks import (  # noqa: F401
    block_present,
    caption_position,
    caption_present,
    citation_format,
    citation_order,
    cross_reference_present,
    formatting_property,
    heading_numbering,
    heading_structure,
    reference_fields,
    required_section,
    section_order,
    uncited_reference,
    undefined_citation,
    word_count,
)
from paperlint_engine.checks.registry import get_check, register_check, registered_checks

__all__ = ["get_check", "register_check", "registered_checks"]
