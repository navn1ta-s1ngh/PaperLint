"""PaperLint's deterministic document-analysis engine.

Standalone Python package with no dependency, direct or transitive, on
FastAPI, SQLAlchemy, PostgreSQL, Celery, Redis, auth, frontend code, or
HTTP (spec §6.1). Runnable and fully testable offline from a plain
Python shell or a pytest run.
"""

from paperlint_engine.api import LintResult, lint_document
from paperlint_engine.issues import EngineSource, Issue, Severity

__all__ = ["EngineSource", "Issue", "LintResult", "Severity", "lint_document"]

__version__ = "0.1.0"
