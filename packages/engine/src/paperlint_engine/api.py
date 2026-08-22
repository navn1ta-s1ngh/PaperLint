"""The engine's public interface: everything outside ``packages/engine``
talks to the engine through these two functions (spec §6).

    lint_tree(document, spec) -> LintResult      # core -- operates on a parsed tree
    lint_document(file_path, spec) -> LintResult # thin wrapper: parse, then lint_tree

Both signatures are unchanged since Phase 1B and stay that way (Phase
1D instruction): no union parameter that sniffs a path vs. an object,
no hidden spec loading inside a lint call. ``load_spec`` stays a
separate, explicit step -- a configuration error (a bad spec file) must
never surface as if it were a lint failure.

## Pipeline

    YAML Spec -> Spec Loader -> Rule Registry -> Scope Resolver -> Check -> Issue

For each rule in the spec, in order:

1. ``engine: llm`` rules are skipped immediately (reason
   ``llm_not_implemented``) -- never scope-resolved, never look up a
   check. The LLM layer is Phase 7 (spec §15).
2. The rule's ``scope`` is resolved against the document
   (``scope_resolver.resolve_scope``). No match -> skipped (reason
   ``scope_not_found``) -- a check never runs against nothing (see that
   module's docstring for why: a missing section must never masquerade
   as a violation of whatever *is* there).
3. The rule's ``check`` name is looked up in the registry (guaranteed to
   exist -- ``rules/loader.py`` already validated this at load time) and
   called with the resolved nodes.
   - If the check is still a stub (``NotImplementedError``), the rule is
     skipped (reason ``check_not_implemented``) -- see ``lint_result.py``:
     as of Phase 1C no shipped spec ever exercises this path, but the
     pipeline still can't crash if a *future* spec does.
   - If the check raises ``checks.exceptions.CheckSkipped`` (Phase 2),
     the rule is skipped with whichever reason the check itself
     supplied (e.g. ``no_references`` -- see ``uncited_reference``).
     This is how a check declines to run itself for a reason only it
     can determine from its own resolved nodes, without ``lint_tree``
     needing to know anything check-specific to make that call.
   - If the check raises anything else, that's a bug in the check, not
     an expected condition -- recorded in ``LintResult.rule_errors``
     (Phase 1D) and evaluation continues with the next rule. One broken
     check must never take down an otherwise-complete report, but it
     must never be silent either: ``status`` becomes
     ``completed_with_errors`` whenever this happens even once.
4. Otherwise the check's issues are collected.

Every collected issue is sorted by ``(paragraph_index, block_id,
rule_id)`` before being returned -- issue ordering is part of the
contract golden-file tests depend on.

``lint_document`` additionally computes ``document.file_hash`` -- the
one piece of ``LintResult`` that needs the file's raw bytes, which
``lint_tree`` never has (it only ever sees an already-parsed
``Document``). The hash is read *after* a successful parse, reusing
the same file ``parse_docx`` already proved openable, rather than
duplicating existence/extension checks ``parse_docx`` already performs.
"""

from __future__ import annotations

import dataclasses
import hashlib
from pathlib import Path

from paperlint_engine._version import ENGINE_VERSION, SCHEMA_VERSION
from paperlint_engine.checks.exceptions import CheckSkipped
from paperlint_engine.checks.registry import get_check
from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.lint_result import (
    DocumentInfo,
    LintResult,
    LintStatus,
    LintSummary,
    RuleError,
    SkippedRule,
    SkipReason,
)
from paperlint_engine.model.document import Document
from paperlint_engine.parser.docx_parser import parse_docx
from paperlint_engine.rules.spec import RuleSpec
from paperlint_engine.scope_resolver import resolve_scope


def lint_tree(document: Document, spec: RuleSpec) -> LintResult:
    issues = []
    skipped: list[SkippedRule] = []
    rule_errors: list[RuleError] = []

    for rule in spec.rules:
        if rule.engine is RuleEngine.LLM:
            skipped.append(SkippedRule(rule_id=rule.id, reason=SkipReason.LLM_NOT_IMPLEMENTED))
            continue

        nodes = resolve_scope(document, rule.scope)
        if not nodes:
            skipped.append(SkippedRule(rule_id=rule.id, reason=SkipReason.SCOPE_NOT_FOUND))
            continue

        check = get_check(rule.check)
        try:
            issues.extend(check(nodes, rule))
        except NotImplementedError:
            skipped.append(SkippedRule(rule_id=rule.id, reason=SkipReason.CHECK_NOT_IMPLEMENTED))
        except CheckSkipped as skip:
            skipped.append(SkippedRule(rule_id=rule.id, reason=skip.reason))
        except Exception as exc:  # noqa: BLE001 -- deliberate isolation boundary, see module docstring
            rule_errors.append(RuleError(rule_id=rule.id, error=str(exc)))

    issues.sort(
        key=lambda issue: (issue.location.paragraph_index, issue.location.block_id, issue.rule_id)
    )

    errors = sum(1 for i in issues if i.severity is Severity.ERROR)
    warnings = sum(1 for i in issues if i.severity is Severity.WARNING)

    return LintResult(
        schema_version=SCHEMA_VERSION,
        engine_version=ENGINE_VERSION,
        spec_version=spec.spec_version,
        template_id=spec.template_id,
        template_name=spec.template_name,
        document=DocumentInfo(
            filename=document.metadata.filename,
            file_hash=None,
            block_count=document.metadata.block_count,
        ),
        status=LintStatus.COMPLETED_WITH_ERRORS if rule_errors else LintStatus.COMPLETED,
        summary=LintSummary(
            errors=errors,
            warnings=warnings,
            total=len(issues),
            skipped=len(skipped),
            rule_errors=len(rule_errors),
        ),
        issues=issues,
        skipped_rules=skipped,
        rule_errors=rule_errors,
    )


def lint_document(file_path: str | Path, spec: RuleSpec) -> LintResult:
    path = Path(file_path)
    document = parse_docx(path)
    file_hash = hashlib.sha256(path.read_bytes()).hexdigest()

    result = lint_tree(document, spec)
    return dataclasses.replace(
        result, document=dataclasses.replace(result.document, file_hash=file_hash)
    )
