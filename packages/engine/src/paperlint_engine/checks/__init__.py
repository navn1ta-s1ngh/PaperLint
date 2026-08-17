"""Check primitives and the registry that maps rule spec names to them.

Importing this package registers every built-in check as a side effect,
so ``paperlint_engine.rules`` can resolve a rule's ``check:`` name
without each caller having to import checks individually.
"""

from paperlint_engine.checks import (  # noqa: F401
    caption_position,
    citation_match,
    section_presence,
    word_count,
)
from paperlint_engine.checks.registry import get_check, register_check, registered_checks

__all__ = ["get_check", "register_check", "registered_checks"]
