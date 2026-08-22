"""The engine's own version and its output schema's version, independent
of anything a caller persists alongside either. Live in their own module
(rather than directly in ``__init__.py``) so internal modules like
``api.py`` can import them without triggering ``paperlint_engine``'s
top-level package init -- avoids a circular import between the package
root and the modules it re-exports from.

Kept as two separate constants (Phase 1D): ``ENGINE_VERSION`` changes
whenever the engine's own code changes; ``SCHEMA_VERSION`` changes only
when ``LintResult``'s JSON shape changes. A check bugfix bumps one; a
new top-level field on the JSON report bumps the other. Conflating them
would make a persisted report's schema impossible to pin independently
of the engine build that produced it (Phase 3 needs exactly that).
"""

ENGINE_VERSION = "0.1.0"
SCHEMA_VERSION = "1.0"
