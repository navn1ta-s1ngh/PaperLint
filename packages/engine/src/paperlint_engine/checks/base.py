"""The contract every check primitive implements.

A check is a pure function: given the nodes the scope resolver matched
for its rule's ``scope`` and the :class:`~paperlint_engine.rules.spec.Rule`
itself, it returns the issues it found. A check never sees the full
document or the raw YAML -- it never resolves its own scope (that's
``scope_resolver.resolve_scope``'s job, run once per rule before the
check is even looked up) and never knows which template it's running
under, only what the rule tells it.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from paperlint_engine.issues import Issue
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule


class Check(Protocol):
    """Callable signature every registered check primitive must match."""

    def __call__(self, nodes: list[Block], rule: Rule) -> list[Issue]: ...
