"""The engine's top-level output: every issue a lint run produced, every
rule it deliberately did *not* run and why, every rule that broke while
running, and enough report-level metadata (Phase 1D) to be a complete,
self-describing product interface on its own -- this is what gets
serialized to JSON and handed to a caller outside the engine.

Skipped rules are part of the result, not a log line -- a rule that
never ran (no LLM provider yet, no matching scope, no implementation
yet) is exactly as important to surface as one that ran and found
nothing, per the same principle that governs scope resolution (see
``scope_resolver.py``): silence must never be mistaken for "checked and
clean." Rule errors (Phase 1D) extend that principle to the other kind
of silence: a check that broke while running must never be mistaken for
a check that ran cleanly and found nothing, either -- see ``api.py``
for how ``lint_tree`` tells the three cases apart.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum

from paperlint_engine.issues import Issue


class SkipReason(str, Enum):
    """Why a rule in the spec produced no issues without being evaluated."""

    LLM_NOT_IMPLEMENTED = "llm_not_implemented"
    """``rule.engine == RuleEngine.LLM`` -- the LLM layer is Phase 7 (spec §15)."""

    SCOPE_NOT_FOUND = "scope_not_found"
    """``rule.scope`` matched no node in the document. A missing section is a
    ``required_section`` finding, never a reason to run a check against
    nothing and report a misleading violation (e.g. "0 words")."""

    CHECK_NOT_IMPLEMENTED = "check_not_implemented"
    """The rule's scope resolved and its check name is registered, but the
    check itself is still a stub (raises ``NotImplementedError``). As of
    Phase 1C, no check named in either shipped spec is a stub -- this
    reason exists for a spec that references a genuinely unimplemented
    check, not for anything either shipped spec currently triggers
    (asserted by ``tests/test_lint.py``)."""

    NO_REFERENCES = "no_references"
    """(Phase 2) The check needs a reference list to do its job
    (``uncited_reference``, ``undefined_citation``) and the document has
    none. Without this, zero references meant "every citation in the
    document is undefined" -- a paper with no reference list has one
    problem, not forty; the missing list itself is ``required_section``'s
    finding. A check requests this via ``checks.exceptions.CheckSkipped``
    (see that module) rather than ``lint_tree`` special-casing which
    checks care about references."""


class LintStatus(str, Enum):
    """Whether every rule that should have run, did."""

    COMPLETED = "completed"
    """Every rule either produced issues, was skipped for a recorded reason,
    or ran cleanly. No check raised an unexpected exception."""

    COMPLETED_WITH_ERRORS = "completed_with_errors"
    """At least one check raised an exception ``lint_tree`` did not expect
    (not ``NotImplementedError``) -- see ``LintResult.rule_errors``. The
    report is still complete for every *other* rule; only the broken
    one's contribution is missing."""


@dataclass(frozen=True, slots=True)
class SkippedRule:
    rule_id: str
    reason: SkipReason


@dataclass(frozen=True, slots=True)
class RuleError:
    """A check that raised an exception ``lint_tree`` did not expect.

    Distinct from :class:`SkippedRule`: a skip is expected and explained
    by the pipeline itself: a rule error is a bug in a check, always
    worth fixing, never silently absorbed into "no issues found."
    """

    rule_id: str
    error: str


@dataclass(frozen=True, slots=True)
class DocumentInfo:
    """Identifying information about the linted file itself, not its content.

    ``file_hash`` is only populated when the result came from
    ``lint_document`` (which reads the file's bytes) -- ``lint_tree``
    operates on an already-parsed ``Document`` with no access to the
    original bytes, so it leaves this ``None`` rather than hashing
    reconstructed text that wouldn't match the source file anyway.
    """

    filename: str
    file_hash: str | None
    block_count: int


@dataclass(frozen=True, slots=True)
class LintSummary:
    """Counts derived from ``LintResult.issues``/``skipped_rules``/
    ``rule_errors`` -- computed once by ``lint_tree``, not left for every
    consumer (the CLI, a future API) to recompute identically.
    """

    errors: int
    warnings: int
    total: int
    skipped: int
    rule_errors: int


@dataclass(frozen=True, slots=True)
class LintResult:
    """A complete lint run: every issue found, every rule skipped, every
    rule that broke, and the report-level metadata needed to trace this
    result back to the exact engine build, ruleset, and document that
    produced it (spec §14) -- all required on every result, never
    attached later by a caller.

    Field order matches the JSON shape (Phase 1D) exactly, since
    ``model.serialize.to_dict`` serializes dataclass fields in
    declaration order and that order is part of the schema this
    result's own golden-file tests lock in.
    """

    schema_version: str
    engine_version: str
    spec_version: str
    template_id: str
    template_name: str
    document: DocumentInfo
    status: LintStatus
    summary: LintSummary
    issues: list[Issue]
    skipped_rules: list[SkippedRule] = field(default_factory=list)
    rule_errors: list[RuleError] = field(default_factory=list)
