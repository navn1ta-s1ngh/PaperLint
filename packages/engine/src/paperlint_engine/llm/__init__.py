"""Optional LLM enrichment layer. Phase 7 (spec §15) -- not called from
``lint_document`` yet. Disabled or unreachable, the deterministic
result is unaffected (spec §8.3).

Importing this package registers every LLM-judgment check as a side
effect (same pattern as ``checks/__init__.py``), so ``rules/loader.py``
can validate an ``engine: llm`` rule's ``check:`` name against the
registry without a document-linting import needing to know these
modules exist individually.
"""

from paperlint_engine.llm import abstract_structure  # noqa: F401
from paperlint_engine.llm.adapter import (
    LLMProvider,
    LLMResponse,
    LLMUnavailableError,
    NullLLMProvider,
)
from paperlint_engine.llm.cache import ResponseCache, content_hash

__all__ = [
    "LLMProvider",
    "LLMResponse",
    "LLMUnavailableError",
    "NullLLMProvider",
    "ResponseCache",
    "content_hash",
]
