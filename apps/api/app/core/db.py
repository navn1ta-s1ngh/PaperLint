"""SQLAlchemy engine/session setup.

Uses ``lazy="dynamic"``-free lazy engine creation so importing this
module never opens a connection -- creating the engine is cheap and
deferred; only using a session touches the network. That's what lets
``app.main`` import (and this scaffold's tests run) without a live
Postgres instance.

Production/local dev always targets Postgres (``docker-compose.yml``);
the ``sqlite://`` branch below exists only so ``apps/api/tests`` can run
in a sandbox with no Postgres server reachable (this worktree's CI/dev
environment has neither Docker nor a local ``postgres`` binary --
documented in the Phase 3 report). ``StaticPool`` + ``check_same_thread``
are what make a single ``sqlite:///:memory:`` database visible across
the multiple connections a request/test can open.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import get_settings


def _make_engine():
    url = get_settings().database_url
    if url.startswith("sqlite"):
        return create_engine(
            url,
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
    return create_engine(url, pool_pre_ping=True)


_engine = _make_engine()
SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
