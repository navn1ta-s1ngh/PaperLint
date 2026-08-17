"""Parser tests -- Phase 1 (spec §15).

Per spec §13.3, these must exercise the real parser against real
``.docx`` fixtures; mocking parser output is explicitly disallowed
anywhere in the engine except the LLM provider layer. Since neither the
parser nor the fixtures exist yet, this file only pins the contract:
``parse_docx`` is importable and currently unimplemented. Do not add
tests here that fabricate parser output to make them pass -- add real
fixtures under ``tests/fixtures/`` (see its README) and real assertions
against them instead.
"""

from __future__ import annotations

import pytest
from paperlint_engine.parser import parse_docx


def test_parse_docx_is_not_yet_implemented():
    with pytest.raises(NotImplementedError):
        parse_docx("tests/fixtures/ieee-valid.docx")
