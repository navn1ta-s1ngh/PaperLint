"""Prompt templates for the judgment-based checks named in spec §8.2.

Each template is sent the minimum relevant text only -- a single
section, never the full paper (spec §8.3). These are placeholders: no
prompt here has been tuned or validated against a real provider, and
none is wired into a rule spec's ``engine: llm`` checks yet.
"""

from __future__ import annotations

PROMPT_TEMPLATES: dict[str, str] = {
    "abstract_structure": (
        "Does the following abstract clearly cover problem, method, "
        "result, and conclusion, in that order? Abstract:\n\n{text}"
    ),
    "introduction_contribution": (
        "Does the following introduction explicitly state the paper's "
        "contribution? Introduction:\n\n{text}"
    ),
    "limitations_statement": (
        "Does the following section acknowledge the work's limitations? "
        "Section:\n\n{text}"
    ),
}
