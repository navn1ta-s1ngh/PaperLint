"""``word_count`` -- the one fully implemented check in Phase 1B.

## Tokenization rule

Concatenate the text of every non-``Heading`` node in scope, separated
by single spaces (a section's own heading title is not judged as part
of its word count -- see the module-level note in
``scope_resolver.py`` on why headings appear in a resolved scope at
all). Split the result on whitespace. For each resulting token:

1. Strip leading and trailing punctuation (``string.punctuation``).
   Internal punctuation is untouched, so a hyphenated token
   (``"state-of-the-art"``) or a slashed one (``"input/output"``)
   survives as a single token and counts as **one** word.
2. If nothing remains after stripping, the token counts as **zero**
   words (e.g. a bare ``"--"``).
3. If what remains is entirely digits *and* the original (unstripped)
   token was wrapped in a matching pair of brackets or parentheses
   (``"[12]"``, ``"(2020)"``), it counts as **zero** words -- this is
   what excludes numbered citation markers and bare parenthetical years
   without excluding ordinary numbers: ``"3.14"`` is not bracketed, so
   it still counts as one word.
4. Otherwise, if what remains contains at least one alphanumeric
   character, it counts as **one** word.

## Space-delimited scripts only (Phase 2 finding, documented not fixed)

Tokenization is ``str.split()``, i.e. splitting on whitespace -- which
assumes a space-delimited script. A script conventionally written
*without* inter-word spaces (CJK being the common case) doesn't
tokenize into per-word units at all: a whole space-less CJK sentence
survives ``.split()`` as a single token (there's no whitespace inside
it to split on), and since CJK characters are letters under
``str.isalnum()``, that one token counts as **exactly one word**
regardless of how many characters or actual words it contains. A
``min``/``max`` word-count rule is therefore not meaningful against
CJK content -- that would need real script-aware segmentation this
check doesn't attempt (out of scope for Phase 2; see the phase
report). Nothing crashes or raises; the count is simply not a
meaningful measurement for such content.
"""

from __future__ import annotations

import string
from typing import TYPE_CHECKING

from paperlint_engine.checks.registry import register_check
from paperlint_engine.issues import Issue
from paperlint_engine.model.document import Caption, Paragraph, Reference
from paperlint_engine.model.location import IssueLocation

if TYPE_CHECKING:
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule


def count_words(text: str) -> int:
    """Word count per the tokenization rule documented above."""

    count = 0
    for token in text.split():
        bracketed = (token.startswith("[") and token.endswith("]")) or (
            token.startswith("(") and token.endswith(")")
        )
        stripped = token.strip(string.punctuation)
        if not stripped:
            continue
        if bracketed and stripped.isdigit():
            continue
        if any(char.isalnum() for char in stripped):
            count += 1
    return count


@register_check("word_count")
def word_count(nodes: list[Block], rule: Rule) -> list[Issue]:
    # Only Paragraph/Caption/Reference carry a `.text` field at all (Heading
    # is deliberately excluded per the tokenization rule above; Figure/Table
    # have no `.text` to include in the first place) -- isinstance against
    # this literal tuple, rather than `getattr(node, "text", "")`, is both
    # the type-safe way to express that and behaviorally identical to the
    # getattr-default-"" version it replaced.
    body_text = " ".join(
        node.text for node in nodes if isinstance(node, (Paragraph, Caption, Reference))
    )
    count = count_words(body_text)

    min_words = rule.params.get("min")
    max_words = rule.params.get("max")
    in_range = (min_words is None or count >= min_words) and (
        max_words is None or count <= max_words
    )
    if in_range:
        return []

    anchor = nodes[0]
    location = IssueLocation(
        block_id=anchor.block_id,
        paragraph_index=anchor.paragraph_index,
        section_path=" > ".join(anchor.section_path),
    )
    return [
        Issue(
            rule_id=rule.id,
            severity=rule.severity,
            engine_source=rule.engine,
            location=location,
            message=rule.message,
            source=rule.source,
            suggestion=None,
            metadata={"word_count": count},
        )
    ]
