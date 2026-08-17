"""Provider adapter boundary for the optional LLM enrichment layer (spec §8, §11).

This is Phase 7 (spec §15) -- deliberately last. No adapter here makes a
network call; the interface exists so the rest of the engine can be
written against it before a real provider is wired in. With no provider
configured, ``lint_document`` must still return a complete deterministic
result (spec §8.3).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class LLMResponse:
    text: str
    provider: str
    model: str


class LLMProvider(Protocol):
    """A swappable LLM backend. Implementations live behind this interface
    so the provider (and whether one is configured at all) never leaks
    into check or rule code.
    """

    def complete(self, prompt: str) -> LLMResponse: ...


class NullLLMProvider:
    """The default provider: always unavailable.

    Used when no LLM is configured, so callers can treat "LLM disabled"
    and "LLM misconfigured" the same way -- a graceful, typed failure
    rather than a crash (spec §8.3).
    """

    def complete(self, prompt: str) -> LLMResponse:
        raise LLMUnavailableError("no LLM provider is configured")


class LLMUnavailableError(RuntimeError):
    """Raised when an LLM check is invoked but no provider can serve it."""
