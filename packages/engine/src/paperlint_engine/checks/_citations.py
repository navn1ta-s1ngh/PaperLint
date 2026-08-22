"""Shared citation parsing for ``citation_format``, ``citation_order``,
``uncited_reference``, and ``undefined_citation``.

Not a registered check itself -- a private helper the citation checks
import, so the citation<->reference matching logic is built the same
way (and only once, conceptually) by whichever of them runs, rather
than each hand-rolling its own regex.

**Two citation styles, not one (Phase 2 finding).** Through Phase 1C,
``uncited_reference``/``undefined_citation`` only understood numeric
``[12]``-style markers -- reasonable while only IEEE (numeric) exercised
them, but a real bug once Elsevier (author-year) started using the same
two checks with a ``uncited_reference`` rule: every reference in an
author-year paper read as "uncited", because no ``[N]`` markers exist in
author-year prose at all. Fixed by generalizing, not by special-casing a
template: both functions below now come in ``numeric`` and
``author_year`` forms, selected by a ``style`` param on the check's own
rule (mirroring ``citation_format``'s existing ``style`` param) --
exactly the same "parameterize it" fix the deterministic checks
already use everywhere else spec §5.4 applies.

**Author-year matching is substring-based, not structured.** A
reference has no parsed ``author``/``year`` fields (spec §11,
``reference_fields``'s own docstring covers why not) -- so an in-text
``(Smith, 2020)`` is matched against a reference by checking whether
*that reference's raw text contains both* "smith" (case-insensitively)
and "2020" as substrings. This is deliberately conservative: it can
under-match (a reference formatted unusually enough that the surname
doesn't appear as written) but should rarely over-match, since a
specific surname-and-year pair co-occurring by coincidence in an
unrelated reference is unlikely. Still a pattern-matching heuristic,
not a guarantee -- reported here as the same category of limitation as
the numeric marker's own false-positive risk below.

**Scope note (false-positive risk, numeric style).** Citation-marker
scanning only looks at ``Paragraph`` nodes, even when a check's resolved
scope also contains ``Figure``/``Table``/``Caption`` nodes (e.g.
``document`` scope) -- captions and table cells are excluded on
purpose, matching ``citation_format``'s own ``body`` scope choice (see
``scope_resolver.py``). This narrows one risk (a caption like "See
Table 2" is never mistaken for a numeric marker) but does not eliminate
the core one: a bracketed number that is not a citation at all -- a
matrix index (``A[1,2]``), an equation reference, a footnote marker --
is indistinguishable from a real citation by pattern alone and will be
picked up here. There is no reliable way to tell these apart from the
document tree without the surrounding semantic context OOXML doesn't
carry, so this is reported as a known limitation rather than
"solved" with a heuristic that would just move the false positives
around.
"""

from __future__ import annotations

import re
from typing import TYPE_CHECKING

from paperlint_engine.model.document import Paragraph

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block

_CITATION_MARKER_RE = re.compile(r"\[\s*\d+(?:\s*[-–,]\s*\d+)*\s*\]")
_RANGE_RE = re.compile(r"^(\d+)\s*[-–]\s*(\d+)$")
_AUTHOR_YEAR_CITATION_RE = re.compile(
    r"\(([A-Z][A-Za-z'-]+)(?:\s+(?:et al\.?|&|and)\s+[A-Z][A-Za-z'-]+)?,?"
    r"\s+((?:19|20)\d{2})[a-z]?\)"
)


def expand_citation_numbers(bracket_contents: str) -> list[int]:
    """``"1"`` -> ``[1]``; ``"1,2"`` -> ``[1, 2]``; ``"1-3"``/``"1–3"`` -> ``[1, 2, 3]``."""

    numbers: list[int] = []
    for part in bracket_contents.split(","):
        part = part.strip()
        range_match = _RANGE_RE.match(part)
        if range_match:
            start, end = int(range_match.group(1)), int(range_match.group(2))
            numbers.extend(range(start, end + 1))
        elif part.isdigit():
            numbers.append(int(part))
    return numbers


def extract_in_text_citation_numbers(nodes: list[Block]) -> dict[int, Block]:
    """Every numeric citation number found across ``Paragraph`` nodes in
    ``nodes``, mapped to the first paragraph it appeared in (document
    order, since ``nodes`` is already document-ordered).
    """

    found: dict[int, Block] = {}
    for node in nodes:
        if not isinstance(node, Paragraph):
            continue
        for match in _CITATION_MARKER_RE.finditer(node.text):
            bracket_contents = match.group(0).strip("[]")
            for number in expand_citation_numbers(bracket_contents):
                found.setdefault(number, node)
    return found


def extract_in_text_author_year_citations(nodes: list[Block]) -> dict[tuple[str, str], Block]:
    """Every ``(Surname, Year)`` citation found across ``Paragraph`` nodes,
    keyed by ``(surname.lower(), year)`` and mapped to the first
    paragraph it appeared in (document order).
    """

    found: dict[tuple[str, str], Block] = {}
    for node in nodes:
        if not isinstance(node, Paragraph):
            continue
        for match in _AUTHOR_YEAR_CITATION_RE.finditer(node.text):
            key = (match.group(1).lower(), match.group(2))
            found.setdefault(key, node)
    return found


def reference_matches_author_year(reference_text: str, surname: str, year: str) -> bool:
    text_lower = reference_text.lower()
    return surname.lower() in text_lower and year in reference_text
