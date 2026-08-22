"""Typed rule-spec loading errors -- mirrors the parser's own exception
pattern (``parser/exceptions.py``): one specific type for "something is
wrong with this input file," never a bare ``KeyError``/``ValueError``
surfacing from deep inside the loader.
"""

from __future__ import annotations


class RuleSpecError(Exception):
    """Raised for any problem loading or validating a rule spec YAML file.

    Every raise site names the file, the offending rule's ``id`` (or
    ``<unknown>`` if the rule has no ``id`` at all), and the specific
    field/value at fault -- so a typo in a spec fails loudly, at load
    time, with enough detail to fix it without reading the loader's
    source.
    """
