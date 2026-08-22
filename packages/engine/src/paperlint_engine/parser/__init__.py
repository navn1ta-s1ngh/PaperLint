"""DOCX parsing: turns a file on disk into a structured document tree."""

from paperlint_engine.parser.docx_parser import parse_docx
from paperlint_engine.parser.exceptions import (
    DocumentNotFoundError,
    DocxParseError,
    InvalidDocxError,
)

__all__ = [
    "DocumentNotFoundError",
    "DocxParseError",
    "InvalidDocxError",
    "parse_docx",
]
