"""The engine's public interface: everything outside ``packages/engine``
talks to the engine through this one function (spec §6).

    lint_document(file_path, rule_spec) -> LintResult

Deliberately thin: it parses once, then runs every rule in the spec
through its registered check, deterministic and LLM rules alike (the
``engine`` field on each rule is what a caller inspects to tell them
apart, not separate code paths here). It calls ``parse_docx``, which is
Phase 1 work and currently raises ``NotImplementedError`` -- so this
function is import-and-shape complete, not run-complete, until the
parser lands.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from paperlint_engine.checks.registry import get_check
from paperlint_engine.issues import Issue
from paperlint_engine.parser.docx_parser import parse_docx
from paperlint_engine.rules.spec import RuleSpec


@dataclass(frozen=True, slots=True)
class LintResult:
    template_id: str
    issues: list[Issue]


def lint_document(file_path: str | Path, rule_spec: RuleSpec) -> LintResult:
    document = parse_docx(file_path)

    issues: list[Issue] = []
    for rule in rule_spec.rules:
        check = get_check(rule.check)
        issues.extend(check(document, rule))

    return LintResult(template_id=rule_spec.template_id, issues=issues)
