"""PaperLint's deterministic document-analysis engine.

Standalone Python package with no dependency, direct or transitive, on
FastAPI, SQLAlchemy, PostgreSQL, Celery, Redis, auth, frontend code, or
HTTP (spec §6.1). Runnable and fully testable offline from a plain
Python shell or a pytest run.
"""

from paperlint_engine._version import ENGINE_VERSION, SCHEMA_VERSION
from paperlint_engine.api import lint_document, lint_tree
from paperlint_engine.enums import RuleEngine, Severity
from paperlint_engine.errors import InputError
from paperlint_engine.issues import Issue
from paperlint_engine.lint_result import (
    DocumentInfo,
    LintResult,
    LintStatus,
    LintSummary,
    RuleError,
    SkippedRule,
    SkipReason,
)
from paperlint_engine.render import render_html
from paperlint_engine.rules import RuleSpec, RuleSpecError, load_spec
from paperlint_engine.rules.errors import RuleSpecError as SpecError

__all__ = [
    "ENGINE_VERSION",
    "SCHEMA_VERSION",
    "DocumentInfo",
    "InputError",
    "Issue",
    "LintResult",
    "LintStatus",
    "LintSummary",
    "RuleEngine",
    "RuleError",
    "RuleSpec",
    "RuleSpecError",
    "Severity",
    "SkipReason",
    "SkippedRule",
    "SpecError",
    "lint_document",
    "lint_tree",
    "load_spec",
    "render_html",
]

__version__ = ENGINE_VERSION
