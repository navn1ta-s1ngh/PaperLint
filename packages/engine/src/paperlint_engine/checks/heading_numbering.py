"""``heading_numbering`` -- flags a heading, at a given level, whose text
doesn't start with a numbering token matching the declared scheme.

```yaml
params:
  scheme: roman_upper      # roman_upper | arabic | none
  applies_to_level: 1
  exclude: ["Abstract", "Index Terms"]     # optional, case-insensitive heading text
```

## Front-matter exclusions are data, not a hardcoded list

Real IEEE/Elsevier papers commonly leave "Abstract" (and, for IEEE,
"Index Terms") as unnumbered level-1 headings even though every other
level-1 section *is* numbered -- Phase 1A's heading model has no
separate "is this front matter" flag, only ``level``, and Abstract sits
at the same level as the numbered sections around it. Rather than
hardcoding ``if heading.text == "Abstract"`` here (exactly the kind of
template-specific Python branch this project forbids), the optional
``exclude`` param lists heading texts (case-insensitive, exact match)
that never participate in this check, however many or few a given
template needs -- Elsevier's spec, which doesn't use "Index Terms",
simply lists a different set, or none at all.

Deferred in Phase 1C's ``heading_structure`` ("Numbering-scheme
validation is deferred, not attempted... comparing prefixes is a
meaningfully different, more failure-prone piece of work than comparing
``level``"). Implemented now, but still scoped narrowly: this checks
that the heading's numbering *token* matches the scheme -- it does
**not** validate hierarchical/sequential correctness (that "2.1" follows
"2", that consecutive same-level headings increment by one). Extending
to that is future work, not attempted here.

## Where the number/title boundary is drawn

Phase 1A only stores a heading's full text (spec §7.2) -- there's no
separately-parsed "number" field. A numbering token is recognized only
when immediately followed by a punctuation separator (``.``, ``)``, or
``:``) with no intervening space -- e.g. ``"I. Introduction"`` matches,
but bare ``"Introduction"`` does not, *even though* a naive
character-class match would treat leading ``"I"`` as a valid
one-character Roman numeral. This is deliberate: English words
routinely start with letters that are also valid Roman numeral
characters (``I``, ``V``, ``X``, ``L``, ``C``, ``D``, ``M`` -- "Introduction",
"Validation", "Discussion", ...), so requiring immediate punctuation is
what keeps ``roman_upper`` from false-positiving on ordinary titles. A
heading numbered with a bare space instead of punctuation (``"I
Introduction"``) is not recognized either, by the same reasoning applied
consistently to ``arabic`` -- a narrower, more conservative check than a
punctuation-optional one, on purpose.

``scheme: none`` always returns no issues (nothing to enforce).
Resolved with ``scope: document``.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Heading
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule

_SCHEME_PATTERNS = {
    "arabic": re.compile(r"^\d+[.):]"),
    "roman_upper": re.compile(r"^[IVXLCDM]+[.):]"),
}


@register_check("heading_numbering")
def heading_numbering(nodes: list[Block], rule: Rule) -> list[Issue]:
    scheme = rule.params["scheme"]
    level = rule.params["applies_to_level"]
    exclude = {name.strip().lower() for name in rule.params.get("exclude", [])}

    if scheme == "none":
        return []
    if scheme not in _SCHEME_PATTERNS:
        raise NotImplementedError(
            f"heading_numbering: scheme {scheme!r} is not implemented "
            f"(supported: {sorted(_SCHEME_PATTERNS)}, plus 'none')"
        )
    pattern = _SCHEME_PATTERNS[scheme]

    issues = []
    for node in nodes:
        if not isinstance(node, Heading) or node.level != level:
            continue
        if node.text.strip().lower() in exclude:
            continue
        if pattern.match(node.text):
            continue

        issues.append(
            Issue(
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
                metadata={"scheme": scheme, "level": level, "text": node.text},
            )
        )
    return issues
