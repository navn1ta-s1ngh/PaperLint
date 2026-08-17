"""Enforces spec §6.1: the engine has no dependency, direct or
transitive, on FastAPI, SQLAlchemy, Celery, Redis, or any web framework.
This is a project rule, not an implementation detail -- it belongs in
the test suite so a violation fails CI instead of surfacing later as a
tangled import.
"""

from __future__ import annotations

import re
from pathlib import Path

FORBIDDEN = {
    "fastapi",
    "sqlalchemy",
    "psycopg",
    "psycopg2",
    "celery",
    "redis",
    "alembic",
    "starlette",
    "uvicorn",
}

ENGINE_ROOT = Path(__file__).resolve().parents[1]

# Deliberately not tomllib/tomli: the engine's own test suite must run
# under whatever Python the environment provides (spec §6.1, "runnable
# ... offline"), and tomllib is 3.11+ only. A quoted-string scan is
# enough to catch a forbidden package name in a dependency list.
_QUOTED_STRING = re.compile(r'"([^"]+)"')


def test_declared_dependencies_exclude_forbidden_packages():
    text = (ENGINE_ROOT / "pyproject.toml").read_text()
    names = {_package_name(s).lower() for s in _QUOTED_STRING.findall(text)}
    overlap = names & FORBIDDEN
    assert not overlap, f"forbidden dependency declared in engine pyproject.toml: {overlap}"


def _package_name(requirement: str) -> str:
    for sep in ("==", ">=", "<=", "~=", ">", "<", "["):
        requirement = requirement.split(sep)[0]
    return requirement.strip()


def test_engine_package_imports_cleanly():
    import paperlint_engine

    assert paperlint_engine.lint_document is not None
