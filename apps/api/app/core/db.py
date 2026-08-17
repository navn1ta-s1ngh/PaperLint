"""SQLAlchemy engine/session setup.

Uses ``lazy="dynamic"``-free lazy engine creation so importing this
module never opens a connection -- creating the engine is cheap and
deferred; only using a session touches the network. That's what lets
``app.main`` import (and this scaffold's tests run) without a live
Postgres instance.
"""

from __future__ import annotations

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

_engine = create_engine(get_settings().database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=_engine, autoflush=False, autocommit=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
