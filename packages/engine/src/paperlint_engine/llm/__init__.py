"""Optional LLM enrichment layer. Phase 7 (spec §15) -- not called from
``lint_document`` yet. Disabled or unreachable, the deterministic
result is unaffected (spec §8.3).
"""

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
