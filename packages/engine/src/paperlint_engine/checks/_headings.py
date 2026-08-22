"""Shared heading-text normalization for checks that compare a heading's
text against a plain section name from ``params`` (``required_section``,
``section_order``).

Not a registered check itself -- a private helper, same pattern as
``checks/_citations.py``.

**Why this exists (Phase 2 finding).** A document that both numbers its
headings (``heading_numbering``, e.g. ``"I. Introduction"``) and
declares required sections/order by plain name (``required_section``,
``section_order``) is an entirely ordinary thing for one template to
want -- but ``required_section``'s exact-text match against
``"introduction"`` silently failed to recognize ``"I. Introduction"`` as
satisfying it, reporting a present, correctly-written section as
*missing*. Fixed by normalizing the same conservative way
``heading_numbering`` recognizes a numbering prefix in the first place
(a Roman-or-arabic run immediately followed by ``.``/``)``/``:``, never
a bare space -- see that check's own docstring for why bare-space
numbering is deliberately not recognized), not by special-casing either
template.
"""

from __future__ import annotations

import re

_NUMBERING_PREFIX_RE = re.compile(r"^(?:[IVXLCDM]+|\d+)[.):]\s*", re.IGNORECASE)


def normalized_heading_text(text: str) -> str:
    return _NUMBERING_PREFIX_RE.sub("", text.strip()).strip().lower()
