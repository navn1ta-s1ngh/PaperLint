"""The contract every check primitive implements.

A check is a pure function: given a parsed :class:`Document` and the
:class:`~paperlint_engine.rules.spec.Rule` invoking it, it returns the
issues it found. Checks never see the rule spec's YAML directly and
never know which template they're running under -- that knowledge lives
in the rule, not the check.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from paperlint_engine.issues import Issue
    from paperlint_engine.model.document import Document
    from paperlint_engine.rules.spec import Rule


class Check(Protocol):
    """Callable signature every registered check primitive must match."""

    def __call__(self, document: Document, rule: Rule) -> list[Issue]: ...
