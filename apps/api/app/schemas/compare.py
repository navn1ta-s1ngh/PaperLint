"""Documents the response shape of ``GET /projects/{id}/compare``
(``docs/API_CONTRACT.md``). Not used as a FastAPI ``response_model`` --
the router builds and returns a plain ``dict`` instead, because the
contract's top-level key is literally ``"from"`` (a Python keyword) and,
more importantly, because ``resolved``/``new``/``persisting`` must stay
raw passthrough dicts (see ``app.schemas.report``'s docstring on why
``result`` gets the same treatment) rather than round-tripping through a
Pydantic model that could reshape them.
"""

from __future__ import annotations

import uuid
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class CompareSide(BaseModel):
    version_id: uuid.UUID
    report_id: uuid.UUID


class CompareResponse(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: CompareSide = Field(alias="from")
    to: CompareSide
    resolved: list[dict[str, Any]]
    new: list[dict[str, Any]]
    persisting: list[dict[str, Any]]
