"""Maps a rule's ``check:`` name (a string in YAML) to the Python callable that runs it.

This indirection is what makes rules data instead of code (spec §5.4):
the rule registry looks up ``"word_count"`` here rather than importing a
specific function, so a new template's YAML never needs a matching code
change unless it needs a genuinely new check primitive.
"""

from __future__ import annotations

from paperlint_engine.checks.base import Check

_REGISTRY: dict[str, Check] = {}


def register_check(name: str):
    """Decorator: registers a check primitive under ``name`` for spec lookup."""

    def decorator(fn: Check) -> Check:
        if name in _REGISTRY:
            raise ValueError(f"check '{name}' is already registered")
        _REGISTRY[name] = fn
        return fn

    return decorator


def get_check(name: str) -> Check:
    """Look up a registered check by name, as referenced from a rule spec."""

    try:
        return _REGISTRY[name]
    except KeyError:
        raise KeyError(
            f"no check registered under '{name}' — "
            f"known checks: {sorted(_REGISTRY)}"
        ) from None


def registered_checks() -> list[str]:
    return sorted(_REGISTRY)
