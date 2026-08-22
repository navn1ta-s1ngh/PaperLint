"""An exception a check can raise to ask ``lint_tree`` to record a
specific, named skip -- distinct from returning issues, from
``NotImplementedError`` (-> ``check_not_implemented``), and from any
other exception (-> a recorded ``rule_errors`` bug).

Exists so a check can say "running me here would be meaningless, and
here's exactly why" without ``lint_tree`` needing to know anything
check-specific to make that call itself (spec §2, "no ``if template ==
...`` in Python" extended to "no ``if check == ...`` either" -- see
``uncited_reference``/``undefined_citation``, the first checks to use
this, for a concrete case: zero references in the document).
"""

from __future__ import annotations

from paperlint_engine.lint_result import SkipReason


class CheckSkipped(Exception):
    """Raised by a check that determined, from its own resolved nodes,
    that evaluating it would be meaningless or misleading -- caught by
    ``api.lint_tree`` and recorded in ``LintResult.skipped_rules`` with
    the given reason, the same way ``scope_not_found``/
    ``check_not_implemented`` are.
    """

    def __init__(self, reason: SkipReason):
        self.reason = reason
        super().__init__(reason.value)
