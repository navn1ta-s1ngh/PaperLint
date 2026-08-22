"""``abstract_structure`` -- LLM-judgment check for whether an abstract
reads clearly and covers problem/method/result/conclusion (spec §8.2,
``llm/prompts.py``).

Moved here in Phase 1C (was briefly a ``checks/`` module): per
ARCHITECTURE §8.3 the LLM layer lives in ``packages/engine/llm/``, and
``checks/`` must contain only deterministic checks -- a structural
guarantee (spec §6.1's isolation principle extended one level down: the
deterministic-vs-LLM split should be visible in *package layout*, not
just the ``engine:`` field in YAML), not a naming preference.

Still registered via the same ``checks.registry`` decorator -- the
registry doesn't care which package calls it, only that the module gets
imported somewhere so registration happens (``llm/__init__.py`` does
this). ``rules/loader.py`` needs this check's name in the registry to
validate an ``engine: llm`` rule referencing it at load time, even
though ``lint_tree`` never actually calls it: every ``engine: llm``
rule is skipped (reason ``llm_not_implemented``) before scope
resolution or a check lookup even happens. Real implementation is
Phase 7 (spec §15).
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from paperlint_engine.checks.registry import register_check

if TYPE_CHECKING:
    from paperlint_engine.issues import Issue
    from paperlint_engine.model.document import Block
    from paperlint_engine.rules.spec import Rule


@register_check("abstract_structure")
def abstract_structure(nodes: list[Block], rule: Rule) -> list[Issue]:
    raise NotImplementedError("abstract_structure is an LLM check — Phase 7, see spec §15")
