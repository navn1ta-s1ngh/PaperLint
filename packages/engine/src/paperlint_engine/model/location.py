"""The location model that lets an issue point back into a document.

Paragraph indexes alone are not sufficient: inserting a single paragraph
shifts every downstream index, and a caption is not meaningfully
addressable by paragraph position. ``block_id`` is therefore the
authoritative key; the rest are retained as human-readable context and
as a fallback when a block cannot be resolved in the viewer.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BlockLocation:
    """Where an issue points to within a single parsed document tree.

    Stable within the version that produced it, not stable across
    versions (see spec §7.3) -- cross-version comparisons must key on
    ``(rule_id, section_path)`` instead of ``block_id``.
    """

    block_id: str
    paragraph_index: int
    section_path: str
