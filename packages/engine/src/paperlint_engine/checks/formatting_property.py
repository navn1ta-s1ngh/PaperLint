"""``formatting_property`` -- one check covering every formatting rule
(font family/size, alignment, line spacing, bold, italic), never a
``font_size_check``/``font_family_check``/... per property. The
property, its expected value, and which level it applies to are all
``params`` (spec §5.4: rules are data).

```yaml
params:
  property: font_size      # font_family | font_size | bold | italic (run)
                            # alignment | line_spacing (paragraph)
  expected: 10
  applies_to: run           # run | paragraph
```

## Run vs. paragraph properties

Formatting lives at the run level in OOXML for font/bold/italic -- one
paragraph can legitimately hold several fonts (Phase 1A, ``model.
document.Run``). Alignment and line spacing, by contrast, are
paragraph-level properties OOXML has no per-run form of at all (Phase 2,
``model.document.Paragraph.alignment``/``line_spacing``). A property
belongs to exactly one of the two ``applies_to`` values; asking for the
wrong combination (e.g. ``property: bold, applies_to: paragraph``)
raises ``NotImplementedError`` rather than silently checking nothing or
guessing which level was meant.

## How a run-level violation is reported when runs disagree

A paragraph can have several runs with different values for the same
property. This check reports **one issue per non-conforming paragraph**,
not one per non-conforming run: every run in that paragraph shares the
same location (runs have no ``block_id`` of their own -- Phase 1A), so
per-run issues would just be noisy duplicates at an identical location.
The issue's ``metadata.found`` lists every distinct actual value found
among the paragraph's non-conforming runs, so "three different font
sizes in one paragraph" is visible as one issue with three found values,
not three issues saying the same location is wrong.

## Unset vs. explicitly wrong (false-positive risk, deliberately narrowed)

``font_family``/``font_size`` are nullable in the model (a run can
leave them unset, inheriting from the paragraph's style rather than
overriding). A run with an unset value is **skipped**, not flagged --
this check can only confirm an *explicit* deviation, never verify that
an inherited value happens to comply, and treating "unknown" as
"violation" would false-positive on any document that relies on
style-level defaults instead of per-run overrides (extremely common in
real manuscripts). ``bold``/``italic`` cannot make this distinction at
all: Phase 1A's ``Run.formatting`` already coerces an unset run-level
bold/italic to ``False`` (see ``parser/docx_parser.py::_extract_runs``),
so "explicitly not bold" and "never set, inherited" are indistinguishable
by the time this check sees them -- a pre-existing Phase 1A modeling
choice, not something introduced here, but one this check inherits and
should not be read as more precise than it is.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Any

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Paragraph
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule

_RUN_ATTR = {
    "font_family": "font_family",
    "font_size": "font_size_pt",
    "bold": "bold",
    "italic": "italic",
}
_PARAGRAPH_ATTR = {
    "alignment": "alignment",
    "line_spacing": "line_spacing",
}


@register_check("formatting_property")
def formatting_property(nodes: list[Block], rule: Rule) -> list[Issue]:
    prop = rule.params["property"]
    expected = rule.params["expected"]
    applies_to = rule.params["applies_to"]

    if applies_to == "run":
        if prop not in _RUN_ATTR:
            raise NotImplementedError(
                f"formatting_property: {prop!r} is not a supported run-level property "
                f"(supported: {sorted(_RUN_ATTR)})"
            )
        return _check_run_property(nodes, rule, _RUN_ATTR[prop], prop, expected)

    if applies_to == "paragraph":
        if prop not in _PARAGRAPH_ATTR:
            raise NotImplementedError(
                f"formatting_property: {prop!r} is not a supported paragraph-level property "
                f"(supported: {sorted(_PARAGRAPH_ATTR)})"
            )
        return _check_paragraph_property(nodes, rule, _PARAGRAPH_ATTR[prop], prop, expected)

    raise NotImplementedError(f"formatting_property: applies_to {applies_to!r} is not implemented")


def _check_run_property(
    nodes: list[Block], rule: Rule, attr: str, prop: str, expected: Any
) -> list[Issue]:
    issues = []
    for node in nodes:
        if not isinstance(node, Paragraph) or not node.runs:
            continue

        found = sorted(
            {
                getattr(run.formatting, attr)
                for run in node.runs
                if getattr(run.formatting, attr) is not None
                and getattr(run.formatting, attr) != expected
            },
            key=str,
        )
        if not found:
            continue

        issues.append(_issue(rule, node, prop, applies_to="run", expected=expected, found=found))
    return issues


def _check_paragraph_property(
    nodes: list[Block], rule: Rule, attr: str, prop: str, expected: Any
) -> list[Issue]:
    issues = []
    for node in nodes:
        if not isinstance(node, Paragraph):
            continue

        actual = getattr(node, attr)
        if actual is None or actual == expected:
            continue

        issues.append(
            _issue(rule, node, prop, applies_to="paragraph", expected=expected, found=actual)
        )
    return issues


def _issue(
    rule: Rule, node: Paragraph, prop: str, *, applies_to: str, expected: Any, found: Any
) -> Issue:
    return Issue(
        rule_id=rule.id,
        severity=rule.severity,
        engine_source=rule.engine,
        location=IssueLocation(
            block_id=node.block_id,
            paragraph_index=node.paragraph_index,
            section_path=" > ".join(node.section_path),
        ),
        message=rule.message,
        source=rule.source,
        suggestion=None,
        metadata={"property": prop, "applies_to": applies_to, "expected": expected, "found": found},
    )
