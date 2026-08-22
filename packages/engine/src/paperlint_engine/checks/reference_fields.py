"""``reference_fields`` -- flags a reference entry missing a field the
template requires.

```yaml
params:
  required: [year]
  optional_warn: [doi]
```

## What's actually detectable, and what isn't

Phase 1A's ``Reference`` model carries only raw, verbatim ``text`` (spec
§11) -- there is no structured ``authors``/``title`` field to check,
because the parser never attempts to split a reference string into
those parts. Reliably separating "the authors" from "the title" out of
free-text reference strings needs conventions that vary by citation
style (name order, quote style, delimiter choice) with no reliable
universal signal -- exactly the kind of position/punctuation-based
inference the project's checks are instructed never to guess at. So
this check supports exactly two fields, each detected by a narrow,
well-defined **content** pattern (not a positional guess):

- ``year`` -- a bare four-digit token shaped like 1900-2099
  (``\\b(19|20)\\d{2}\\b``)
- ``doi`` -- the standardized DOI prefix (``\\b10\\.\\d{4,9}/\\S+``)

Requesting any other field name (``authors``, ``title``, ...) raises
``NotImplementedError`` -- reported as unsupported rather than
approximated with a guess that would be wrong as often as right.

## ``required`` vs. ``optional_warn``

A missing ``required`` field is reported at the rule's own declared
``severity``. A missing ``optional_warn`` field is always reported as
``Severity.WARNING``, regardless of the rule's ``severity`` -- the
"warn" in the param name is itself the severity specification, encoded
as data the same way everything else about a rule is (spec §5.4), not a
special case hardcoded here for one field name.

Resolved with ``scope: reference`` -- this check only ever needs
``document.references``, never body text or blocks.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from paperlint_engine.checks.registry import register_check
from paperlint_engine.enums import Severity
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Reference
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule

_DETECTORS = {
    "year": re.compile(r"\b(19|20)\d{2}\b"),
    "doi": re.compile(r"\b10\.\d{4,9}/\S+"),
}


@register_check("reference_fields")
def reference_fields(nodes: list[Block], rule: Rule) -> list[Issue]:
    required = rule.params.get("required", [])
    optional_warn = rule.params.get("optional_warn", [])

    for field_name in [*required, *optional_warn]:
        if field_name not in _DETECTORS:
            raise NotImplementedError(
                f"reference_fields: {field_name!r} cannot be reliably detected "
                f"(supported: {sorted(_DETECTORS)})"
            )

    issues = []
    for reference in nodes:
        if not isinstance(reference, Reference):
            continue
        for field_name in required:
            if not _DETECTORS[field_name].search(reference.text):
                issues.append(_issue(rule, reference, field_name, rule.severity, "required"))
        for field_name in optional_warn:
            if not _DETECTORS[field_name].search(reference.text):
                issues.append(
                    _issue(rule, reference, field_name, Severity.WARNING, "optional_warn")
                )
    return issues


def _issue(
    rule: Rule, reference: Reference, field_name: str, severity: Severity, kind: str
) -> Issue:
    return Issue(
        rule_id=rule.id,
        severity=severity,
        engine_source=rule.engine,
        location=IssueLocation(
            block_id=reference.block_id,
            paragraph_index=reference.paragraph_index,
            section_path=" > ".join(reference.section_path),
        ),
        message=rule.message,
        source=rule.source,
        suggestion=None,
        metadata={"reference_index": reference.index, "missing_field": field_name, "kind": kind},
    )
