"""Top-level error taxonomy for callers outside the engine (CLI, and
eventually the API/worker) -- three kinds, kept strictly distinct
(Phase 1D):

- **Input error**: something wrong with the document file itself --
  missing, wrong extension, corrupt archive. No ``LintResult`` is
  produced. ``parser.exceptions.DocxParseError`` (Phase 1A) inherits
  from :class:`InputError` below, so ``DocumentNotFoundError``/
  ``InvalidDocxError`` already *are* input errors without any wrapping
  -- this module adds the common ancestor, it doesn't replace anything.
- **Spec error**: something wrong with a rule spec YAML file. This is
  ``rules.errors.RuleSpecError`` (Phase 1B), reused as-is and re-exported
  under the name ``SpecError`` from the top-level package -- see
  ``__init__.py``. Raised by ``load_spec``, never reaches linting.
- A rule execution failure is deliberately **not** an exception type at
  all: ``lint_tree`` catches it and records it in
  ``LintResult.rule_errors`` instead (see ``api.py``). Only genuine
  input/configuration problems raise; a broken check does not abort an
  otherwise-complete report.
"""

from __future__ import annotations


class InputError(Exception):
    """Raised for any problem with the input document file itself."""
