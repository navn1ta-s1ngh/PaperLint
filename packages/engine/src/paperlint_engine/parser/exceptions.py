"""Typed parser errors.

Deliberately distinct from Python's built-in ``FileNotFoundError``/
``ValueError`` so a caller can catch "problem with this specific input
file" without also catching unrelated bugs elsewhere in the parser.

``DocxParseError`` inherits from :class:`~paperlint_engine.errors.InputError`
(Phase 1D) -- a caller outside the engine (the CLI) catches the one
taxonomy-level ``InputError`` rather than needing to know the parser has
its own, more specific hierarchy underneath it.
"""

from __future__ import annotations

from paperlint_engine.errors import InputError


class DocxParseError(InputError):
    """Base class for every error the parser raises about its input."""


class DocumentNotFoundError(DocxParseError):
    """The given path does not exist."""


class InvalidDocxError(DocxParseError):
    """The given path exists but is not a readable ``.docx`` file --
    wrong extension, corrupted archive, or missing OOXML parts.
    """
