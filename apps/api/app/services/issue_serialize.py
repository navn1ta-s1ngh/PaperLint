"""Turns a persisted ``Issue`` row back into the engine's own ``Issue``
JSON shape (``paperlint_engine.issues.Issue``, same as an entry in
``result.issues`` on ``GET /reports/{id}``).

Used only by ``GET /projects/{id}/compare`` -- the contract says its
``resolved``/``new``/``persisting`` arrays hold "full Issue objects (the
engine's own shape, same as inside ``result.issues`` above) -- not ids
requiring a second fetch." ``GET /reports/{id}`` itself never uses this:
that route returns ``reports.result`` verbatim (see
``app.models.report``), never reconstructs it from rows.
"""

from __future__ import annotations

from typing import Any

from app.models.issue import Issue


def issue_row_to_dict(issue: Issue) -> dict[str, Any]:
    return {
        "rule_id": issue.rule_id,
        "severity": issue.severity.value,
        "engine_source": issue.engine_source.value,
        "location": {
            "block_id": issue.block_id,
            "paragraph_index": issue.paragraph_index,
            "section_path": issue.section_path,
        },
        "message": issue.message,
        "source": issue.source,
        "suggestion": issue.suggestion,
        "metadata": issue.metadata_,
    }
