"""Turns the dataclass-based document model into a plain, JSON-safe structure.

Deliberately not ``dataclasses.asdict`` alone: that recurses fine for
nested dataclasses but leaves ``Enum``/``datetime`` members as
themselves rather than JSON-safe primitives, and this module is the one
place that needs to know how to flatten every type the model actually
uses.
"""

from __future__ import annotations

import dataclasses
from datetime import datetime
from enum import Enum
from typing import Any


def to_dict(obj: Any) -> Any:
    """Recursively convert a document-model value into plain dicts, lists,
    and JSON-primitive scalars. No ``python-docx``/``lxml`` object ever
    reaches this function -- the parser converts those to plain values
    before building model instances, so there is nothing library-specific
    left to strip here.
    """

    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        return {f.name: to_dict(getattr(obj, f.name)) for f in dataclasses.fields(obj)}
    if isinstance(obj, Enum):
        return obj.value
    if isinstance(obj, datetime):
        return obj.isoformat()
    if isinstance(obj, (list, tuple)):
        return [to_dict(item) for item in obj]
    if isinstance(obj, dict):
        return {key: to_dict(value) for key, value in obj.items()}
    return obj
