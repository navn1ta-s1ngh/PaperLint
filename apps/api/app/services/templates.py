"""Resolves a ``template_id`` (canonical id or alias) against the engine's
own bundled specs -- mirrors ``paperlint_engine.cli``'s ``_resolve_template``
exactly (same ``discover_templates`` + ``importlib.resources.as_file``
pattern), so the API and the CLI can never disagree about which
``template_id`` values are valid (``docs/API_CONTRACT.md``: "``template_id``
must resolve against the engine's bundled templates").

This module contains no linting logic of its own (spec §6.3) -- it only
locates and loads a spec file; the engine (``load_spec``/``lint_document``)
does everything else.
"""

from __future__ import annotations

from importlib.resources import as_file, files
from pathlib import Path

from paperlint_engine import RuleSpec, SpecError, load_spec
from paperlint_engine.rules import discover_templates


def discover_bundled_templates() -> dict[str, Path]:
    with as_file(files("paperlint_engine").joinpath("specs")) as bundled_dir:
        return discover_templates(bundled_dir)


def resolve_template_spec(template_id: str) -> RuleSpec | None:
    """Returns the loaded spec for ``template_id``, or ``None`` if it
    doesn't match any bundled template's ``template_id``/alias. Propagates
    :class:`SpecError` unchanged if the matched spec file itself is
    invalid -- that's a server bug (a bad shipped spec), not a client
    mistake, and callers map it to ``SPEC_ERROR`` (500).
    """

    templates = discover_bundled_templates()
    path = templates.get(template_id)
    if path is None:
        return None
    return load_spec(path)


__all__ = ["SpecError", "discover_bundled_templates", "resolve_template_spec"]
