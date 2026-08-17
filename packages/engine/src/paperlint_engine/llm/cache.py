"""Content-hash cache boundary for LLM responses (spec §8.3, §12: "Caching").

Keys on a hash of the exact text sent, so re-analyzing an unchanged
section never re-triggers a provider call. Backing store is unspecified
here -- Phase 7 wires this to Redis; this scaffold only fixes the
interface.
"""

from __future__ import annotations

import hashlib
from typing import Protocol


def content_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class ResponseCache(Protocol):
    def get(self, key: str) -> str | None: ...

    def set(self, key: str, value: str) -> None: ...


class InMemoryResponseCache:
    """Trivial in-process cache, useful for tests. Not the Phase 7 backend."""

    def __init__(self) -> None:
        self._store: dict[str, str] = {}

    def get(self, key: str) -> str | None:
        return self._store.get(key)

    def set(self, key: str, value: str) -> None:
        self._store[key] = value
