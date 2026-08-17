"""SQLAlchemy declarative base shared by every model in this package."""

from __future__ import annotations

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
