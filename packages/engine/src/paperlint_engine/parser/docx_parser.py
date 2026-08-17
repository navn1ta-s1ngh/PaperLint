"""The DOCX parser.

This is Phase 1 work (spec §15) and is deliberately not implemented in
this scaffold. The signature and its contract are fixed now so the rest
of the engine -- the rule registry, checks, and ``lint_document`` -- can
be built and tested against it before the parser exists.

Intended implementation approach (spec §7, §11): read the OOXML body via
``python-docx`` for paragraph/run structure and drop to raw XML via
``lxml`` where formatting detail lives below what ``python-docx``
exposes. Block IDs are assigned in document order during this pass.
"""

from __future__ import annotations

from pathlib import Path

from paperlint_engine.model.document import Document


def parse_docx(file_path: str | Path) -> Document:
    """Parse a ``.docx`` file into a structured :class:`Document` tree.

    Not implemented yet -- this is Phase 1 (spec §15, "Parsing is where
    the risk lives; prove it first"). Raises ``NotImplementedError``
    until the real parser lands.
    """

    raise NotImplementedError(
        "parse_docx is Phase 1 work — see specs/ieee-conference.yaml and "
        "packages/engine/tests/fixtures/README.md for the fixtures it "
        "will be validated against."
    )
