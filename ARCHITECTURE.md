# Architecture

## Data flow

```text
Next.js Web  ──HTTP──►  FastAPI API
                            │
              ┌─────────────┼───────────────┐
              ▼             ▼               ▼
         PostgreSQL   Object Storage       Redis
        (users,       (uploaded .docx,     (job broker +
         projects,     presigned URLs)      future LLM cache)
         versions,                            │
         reports,                             ▼
         issues)                           Celery
                                               │
                                               ▼
                                     PaperLint Engine
                                     (packages/engine)
                                               │
                                    ┌──────────┴──────────┐
                                    ▼                     ▼
                              Deterministic            Optional
                                  Rules                  LLM
                                    │                     │
                                    └──────────┬──────────┘
                                               ▼
                                            Issues
                                               │
                                               ▼
                                       Report (persisted
                                        by API/worker)
```

A version is uploaded by the web app, stored in object storage via a
presigned URL issued by the API, and registered against a project. The
API creates a `Report` row and dispatches a Celery task. The worker
downloads the file, calls `paperlint_engine.lint_document(file_path,
rule_spec)`, and persists the returned issues. The web app polls (or
will, via WebSocket in Phase 5) the report's status and renders its
issue list once complete.

## Boundaries

### Frontend (`apps/web`)

Next.js + TypeScript + Tailwind. Presentation, navigation, and issue
interaction only. It never interprets a rule or computes a violation —
every judgment the app makes about a document comes from the API,
which got it from the engine. `lib/api-client.ts` is the only place
that talks to the backend; components render props.

### API (`apps/api`)

FastAPI. Owns auth, persistence (SQLAlchemy models + Alembic
migrations), presigned upload URLs, and job dispatch. **Contains no
linting logic.** If a formatting rule were ever added to a router
handler, that would be a boundary violation — the fix is always to add
the capability to the engine, not to the API.

### Engine (`packages/engine`) — the core boundary

A standalone Python package. Its public interface is one function:

```python
lint_document(file_path, rule_spec) -> LintResult
```

**Hard dependency rule:** the engine has no dependency, direct or
transitive, on FastAPI, SQLAlchemy, PostgreSQL, Celery, Redis, auth, or
any web framework concept. It must be importable and testable from a
plain Python shell with nothing running — no database, no broker, no
network. `packages/engine/tests/test_engine_boundary.py` enforces this
by scanning the package's declared dependencies for forbidden names.

**Why isolated:** this is what makes the deterministic result
reproducible and demoable independent of infrastructure, and what makes
"rules are data" actually true — a new journal template is a YAML file
in `specs/`, never a code change to a web framework's route handler.
The engine's own dependency set is a strict subset of the project's:
`python-docx`, `lxml`, a YAML parser, and pytest.

Internally: `parser/` turns a `.docx` file into a structured
`Document` tree (`model/`), `rules/` loads a template's YAML spec into
`Rule`/`RuleSpec` objects, `checks/` holds the registry of check
primitives a rule's `check:` field resolves to, and `llm/` is the
optional, currently-inert enrichment boundary.

#### Parser (`packages/engine/src/paperlint_engine/parser/`)

Converts a `.docx` file into the structured `Document` tree above.
Implemented (Phase 1A). Rule evaluation against that tree is Phase 1B,
described below — one check (`word_count`) is real, the rest are
registered stubs.

**Why python-docx, and where OOXML takes over.** python-docx handles
everything with a stable, documented API: paragraphs, runs, run
formatting, tables, core properties. Raw OOXML (via `lxml`, isolated in
`parser/ooxml.py`) is used only for the two things python-docx has no
API for at all:

- **True document order.** `document.paragraphs` and `document.tables`
  are two separate flat lists — interleaving a table between two
  paragraphs is lost. `ooxml.iter_block_items` walks
  `document.element.body`'s children directly and re-wraps each `<w:p>`/
  `<w:tbl>` as a python-docx `Paragraph`/`Table`, recovering real order.
- **Embedded images.** python-docx has no image-discovery API. Finding a
  `<w:drawing>`'s `<a:blip r:embed="rIdN">` and its `<wp:extent>` (for
  size) needs a direct walk of the run's XML.

**The document model** (`model/document.py`) is a flat,
document-ordered `Document.blocks` list — `Heading | Paragraph | Figure
| Caption | Table`, plus a sibling `Document.references` list — rather
than paragraphs nested inside section containers. OOXML has no native
"section" construct matching Abstract/Introduction/Method boundaries;
those are inferred from heading order while parsing. Modeling that
inference as an attribute every block carries (`section_path`, a
breadcrumb list like `["Methods", "Dataset"]`) matches how the
information actually arises, and matches the issue location model (spec
§7.4) directly: an issue's location is three flat fields —
`(block_id, paragraph_index, section_path)` — not a path through a
tree.

**Block IDs** are assigned in a dedicated pass, after classification is
final: `p-1`, `heading-1`, `figure-1`, `caption-1`, `table-1`, `ref-1`,
per-type counters incrementing in document order. This has to happen
*after* caption/reference classification, not during the initial walk,
because a paragraph's final kind (plain body paragraph vs. caption vs.
reference entry) can only be known once its neighbors and the
document's reference-heading position are known — and a caption printed
*above* its figure needs the figure's ID to already exist even though
the figure appears later in the raw document order. IDs are
deterministic (same file → same IDs, verified by a parse-twice-and-
compare test) and stable only within one parse — spec §7.3 already
established they're never stable across versions, since a re-upload is
a fresh parse of a different file.

**Caption detection** is a heuristic, not a guarantee: for each
figure/table, its immediately adjacent paragraph (next, then previous)
is tested against a `Figure N` / `Table N` text pattern. A match links
it; no match leaves the figure/table with no caption. This is
deliberately conservative — spec §9 warns against pretending caption
detection is perfect — and is enough to let a future `caption_position`
check compare a caption's list position against its target's.

**Known limitations**, stated plainly rather than silently absorbed:

- A paragraph that mixes body text with an embedded image becomes a
  `Figure` block; any co-located text is not separately preserved
  (images are almost always alone in their own paragraph in practice).
- Merged table cells are not collapsed — python-docx reports the same
  text at every grid position a merge spans.
- Heading detection relies on Word's built-in `Title`/`Heading N`
  paragraph styles. A document using manually bold-and-large-font
  paragraphs instead of real heading styles will not be recognized as
  having headings at all.
- Reference-entry splitting assumes one reference per paragraph between
  a `References`/`Bibliography` heading and the next same-or-higher
  heading (or end of document) — a manuscript that wraps a single
  reference across two paragraphs will be split into two entries.

#### Rule pipeline (`packages/engine/src/paperlint_engine/`, Phase 1B/1C)

```text
YAML Spec → Spec Loader → Rule Registry → Scope Resolver → Check → Issue
```

`rules/loader.py` reads a spec's `spec_version` and `rules:` list and
validates every rule *at load time*, not the first time it happens to
run: every required field present, no unknown fields, no duplicate
`id`s within the file, `severity`/`engine` are valid enum values, and —
the one that would otherwise fail silently — `check` names a check that
is actually registered (in `checks/` *or* `llm/` — both register into
the same registry, see below). A typo in any of these breaks the spec
immediately with the file, the rule id, and the specific problem named
(`RuleSpecError`), never a bare `KeyError` surfacing later mid-run.

`checks/registry.py` maps a `check:` name to its implementation via a
`@register_check("name")` decorator; the loader only ever *queries* that
registry (`registered_checks()`), it never enumerates check names
itself — adding a new check requires no change to the loader.
`checks/` contains only deterministic checks; a check backing an
`engine: llm` rule lives in `llm/` instead (`llm/abstract_structure.py`)
and registers into the same registry from there — a structural
guarantee that the deterministic/LLM split is visible in package
layout, not just in a YAML field (1C.0.c).

**`lint_tree(document, spec) -> LintResult`** (`api.py`) is the engine's
second entrypoint alongside `lint_document` (which just parses, then
calls `lint_tree`). For every rule in the spec, in order:

1. `rule.engine == RuleEngine.LLM` → skipped immediately, reason
   `llm_not_implemented`. Never scope-resolved, never looked up in the
   registry — the LLM layer is Phase 7.
2. `scope_resolver.resolve_scope(document, rule.scope)` → no match →
   skipped, reason `scope_not_found`. The check never runs.
3. Otherwise the registered check is called with the resolved nodes. If
   it's still a stub and raises `NotImplementedError`, the rule is
   skipped, reason `check_not_implemented`, rather than crashing every
   other rule's evaluation. As of Phase 1C, **no check named in either
   shipped spec is a stub** — `check_not_implemented` is asserted absent
   for both `specs/*.yaml` (`test_lint.py`); the reason still exists in
   the model for a spec that references a genuinely unimplemented check
   (there are none of those left registered at all, in fact — every
   check `checks/`/`llm/` expose is either fully implemented or, for
   `abstract_structure`, never reached because its rule is always
   `engine: llm`).
4. Otherwise its issues are collected.

Every skip is recorded in `LintResult.skipped_rules` — visible in the
result, never silently dropped — alongside `LintResult.issues`, which
is always sorted by `(paragraph_index, block_id, rule_id)` before being
returned, so golden-file comparisons (`tests/expected/*.json`) have
something stable to diff against.

**Scope-resolution contract** (`scope_resolver.py`), extended in Phase
1C from a single "document or section name" dispatch to two scope
kinds:

- **Structural scopes** — a fixed, reserved vocabulary matched by node
  type: `"document"` (every block *and* every reference — widened in
  1C, see below), `"body"` (`Paragraph` blocks only), `"figure"`,
  `"table"` (that block type only), `"reference"` (`document.references`
  only — closes the Phase 1B gap where the reference list was
  unreachable through the resolver at all).
- **Section scopes** — anything else is a section name: a block is
  included if that name (case-insensitive) is an **exact match**
  (confirmed already correct in Phase 1B, not a Phase 1C fix) against
  one element of the block's `section_path` — not a substring, so
  `"Introduction"` does not also match `"Introduction to the Method"`.
  Matches *any* element of the path, not just the last, so `"methods"`
  also matches paragraphs under `"Methods" > "Dataset"`.

A scope resolving to zero nodes — a structural scope naming a real but
absent node type (no figures in this paper), or a section scope naming
a real but absent section — is not an error, in either case: both
return an empty list, and `lint_tree` turns that into `scope_not_found`
rather than running a check against nothing (still true from 1B: a
missing section must never masquerade as a violation of whatever *is*
there). There is deliberately no third "spec error" category for an
unaddressable scope string: the dispatch is total by construction
(every string is either one of five reserved names or a section name),
and section names are inherently open — user-authored, per document —
so there is nothing left for the loader to validate about a scope
string without a document to check it against. Making a specific
check's scope requirement enforceable at load time would need checks to
declare their own required scope kind, which no check needs badly
enough this phase to justify the added surface.

**"document" scope was widened in Phase 1C** to include
`document.references` alongside `document.blocks`. Reason:
`uncited_reference`/`undefined_citation` need both the reference list
*and* body text to cross-reference in a single pass, and a check only
ever sees the result of *its own* rule's one scope — there's no other
channel for the reference list to reach it through. This is also why
`Block` (`model/document.py`) now includes `Reference` in its type
union: it needs to be typed as a node like any other to flow through
`resolve_scope`'s return type.

**Heading inclusion.** A section scope's own heading is always part of
what it returns (a heading's `section_path` includes itself, from Phase
1A). Two ways to opt out, and every Phase 1C check uses one or the
other rather than inlining its own `isinstance` filter:

- Prefer the `"body"` structural scope over a section-name scope, for a
  check that wants plain paragraph text regardless of section —
  `citation_format` and the paragraph half of
  `uncited_reference`/`undefined_citation` do this.
- Call `scope_resolver.exclude_headings(nodes)` on an already-resolved
  section scope, for a check that specifically needs a *section's*
  content minus its own heading. No Phase 1C check needs this
  combination (`required_section`/`block_present`/`heading_structure`/
  `caption_position` all *want* headings present, since they inspect
  heading structure itself), but the convention exists now so the next
  check that does need it doesn't reinvent it.

`word_count` (Phase 1B) predates this convention and still filters
`Heading` inline — left as-is rather than rewritten this phase, per
instruction, but it's the one check that doesn't follow the pattern
above.

**Tokenization rule** (`checks/word_count.py`, the check's own
docstring has the authoritative version). Concatenate the text of every
non-`Heading` node in scope with single spaces, then split on
whitespace. For each token: strip leading/trailing punctuation only
(internal punctuation survives, so `"state-of-the-art"` and
`"input/output"` each count as one word); an empty remainder counts as
zero; a remainder that's entirely digits *and* was originally wrapped in
matching brackets or parentheses (`"[12]"`, `"(2020)"`) counts as zero —
this is what excludes citation markers and bare parenthetical years
without excluding ordinary numbers like `"3.14"`; anything else with at
least one alphanumeric character counts as one.

#### Deterministic checks (Phase 1C, extended Phase 2)

Every check below follows the same design constraint: **no
template-specific value is ever a Python branch.** A section name, a
caption target/position, a citation style — all `params`, sourced from
YAML. Two rules using the same check with different `params` is the
normal case, not a special one (spec §5.4: rules are data).

| Check | Params | Scope | What it covers |
|---|---|---|---|
| `word_count` (1B) | `min`, `max` | section name | Word count out of range. |
| `required_section` | `section`, `allow_empty` | `document` | A named section missing, or present but empty. One implementation for what would otherwise be `abstract_present`, `conclusion_present`, `references_present`, etc. |
| `block_present` | `role` (`"title"` only, this phase), `allow_empty` | `document` | A document-level block that isn't a section (only the title, so far). |
| `heading_structure` | `max_level_skip` | `document` | A heading level skip (H1 → H3 with no H2). **Not** numbering-scheme validation — that's `heading_numbering`, below. |
| `caption_position` | `target` (`figure`\|`table`), `position` (`above`\|`below`) | `document` | A caption on the wrong side of its figure/table. One implementation, both targets. Only flags *wrong-side*; a missing caption is `caption_present`'s job. |
| `caption_present` (2) | `target` (`figure`\|`table`) | `document` | A figure/table with **no** caption linked at all — the gap `caption_position` deliberately doesn't cover (Phase 1C explicitly left "no caption" undetected; closed in Phase 2). |
| `citation_format` | `style` (`numeric`\|`author_year`) | `body` | An in-text citation not matching the declared style. |
| `uncited_reference` | `style` (`numeric`\|`author_year`, **required since Phase 2**) | `document` | A reference in the list never cited in the body. Skips with reason `no_references` (Phase 2) rather than flagging every reference when the list is empty. |
| `undefined_citation` | `style` (`numeric`\|`author_year`, **required since Phase 2**) | `document` | An in-text citation with no matching reference. The inverse of the above; both share `checks/_citations.py`'s numeric/author-year matching so the two directions agree on what counts as a citation. Same `no_references` skip. |
| `formatting_property` (2) | `applies_to` (`run`\|`paragraph`), `property` (`font_family`\|`font_size`\|`line_spacing`\|`alignment`\|`bold`\|`italic`), `expected`, `exclude` | section name | A paragraph/run-level formatting value that doesn't match `expected`. One issue per non-conforming *paragraph* (not per run) — `metadata.found` lists every distinct mismatched value seen among that paragraph's runs, so a paragraph with three differently-wrong runs is one issue, fully described, not three. A run/paragraph attribute the parser never captured (unset in the source `.docx`) is skipped, never flagged as "wrong." |
| `section_order` (2) | `order`, `mode` (`subsequence` only) | `document` | A section appearing out of declared relative order. Sections absent entirely never trigger this — that's `required_section`'s job; a numbering prefix (`"I. Introduction"`) is stripped before matching (see the Phase 2 finding below). |
| `citation_order` (2) | none | `body` | Numbered citations not appearing in ascending first-occurrence order. No `style` param: meaningless for `author_year`, so a spec simply omits this rule rather than branching on style in Python. |
| `reference_fields` (2) | `required`, `optional_warn` | `document` | A reference missing a field the template requires (`required`, `Severity.ERROR`) or one the template only recommends (`optional_warn`, always `Severity.WARNING`). Only fields the parser can honestly extract from raw reference text (`year`, `doi` — regex-detected) are supported; `authors`/`title` raise `NotImplementedError` rather than guess from punctuation/position. |
| `cross_reference_present` (2) | `target` (`figure`\|`table`), `patterns` | `document` | A figure/table never mentioned in body text (e.g. "as shown in Fig. 3"). `patterns` are `{n}`-templated strings from YAML, substituted with the target's 1-based position (`Figure.figure_index`/`Table.table_index`) and matched case-insensitively as a substring — deliberately not a strict regex, since cross-reference phrasing varies too much to pin down further. |
| `heading_numbering` (2) | `scheme` (`roman_upper`\|`arabic`\|`none`), `applies_to_level`, `exclude` | `document` | A heading missing its expected numbering prefix. `exclude` (heading text list) exists because real templates conventionally leave specific sections (Abstract, Index Terms, References) unnumbered even when every other section is — a data-driven exception list, not a hardcoded section name in Python. |

**Phase 2 rule-to-check ratio.** `ieee-conference.yaml` reached 25
executing rules over these checks (26 declared; one, the LLM
`abstract_structure` rule, always skips — Phase 7); `elsevier-generic.yaml`
reached 15 executing rules, 0 skips. Both valid fixtures
(`ieee-valid.docx`/`elsevier-valid.docx`) still produce exactly zero
issues against their full ruleset — a false positive there is a bug in
a check, never a reason to weaken a fixture.

**What broke expanding Elsevier, and how it was fixed (the central
Phase 2 finding).** Two real bugs, both fixed by generalizing a check's
`params`, never by branching on template:

1. `uncited_reference`/`undefined_citation` originally only recognized
   numeric `[N]` markers. The moment Elsevier's (author-year) spec used
   them, *every* reference read as "uncited," since author-year prose
   has no numeric markers at all. Fixed by adding author-year matching
   to `checks/_citations.py` and a required `style` param that dispatches
   to the right matcher — not a `if template == "elsevier"` branch.
2. `heading_numbering` (numbering prefixes like `"I. Introduction"`) and
   `required_section`/`section_order` (exact heading-text matching
   against plain names like `"Introduction"`) are two entirely ordinary
   things for the same template to want at once — but exact-text
   matching didn't recognize a numbered heading as satisfying a plain
   section name, so a present, correctly-written section was reported
   *missing*. Fixed with a shared, conservative prefix-stripping
   normalizer (`checks/_headings.py`), applied by both checks.

A third case was caught proactively, before it shipped: applying
`heading_numbering` uniformly to every level-1 heading would have
flagged conventionally-unnumbered sections (Abstract, Index Terms) as
violations. Fixed with the `exclude` param above, before it ever became
a false positive in a real fixture.

**Why `required_section`/`block_present` resolve `document`, never the
section/block they're checking for.** If the section doesn't exist, a
section-name scope for it resolves to nothing and `lint_tree` records
`scope_not_found` *before the check is ever called* — exactly backwards
for a check whose entire job is detecting absence. Getting the whole
document instead makes presence/absence the check's own decision.

**Numbering-scheme validation is deferred**, not attempted in
`heading_structure`. Comparing `level` (an int Phase 1A already extracts
reliably) is a fundamentally different, much safer piece of work than
parsing and comparing the numeral prefixes headings carry as plain text
(`"2.1"` must follow `"2"`, must not follow `"1.3"`) — those prefixes
are inconsistent across templates and often absent entirely, so
numbering-scheme checking is left for a future phase rather than
attempted with a heuristic likely to be wrong as often as right.

**Citation-marker false-positive risk (`citation_format`,
`uncited_reference`, `undefined_citation`, `checks/_citations.py`).**
Scanning is restricted to `Paragraph` text — tables, captions, and
anything else structural are excluded, so a caption like "See Table 2"
or a table cell full of bracketed indices is never mistaken for a
citation. That narrows one risk but does not eliminate the core one: a
bracketed number that is not a citation at all — a matrix index
(`A[1,2]`), an equation or footnote reference — is indistinguishable
from a numeric citation marker by pattern alone, and there is no
reliable way to tell them apart from the document tree without semantic
context OOXML does not carry. Reported here as a known limitation
rather than "solved" with a heuristic that would just relocate the
false positives.

#### End-to-end engine flow, error taxonomy, and the CLI (Phase 1D)

```text
DOCX → parse_docx() → Structured Document
                              ↓
YAML → load_spec() → RuleSpec → Rule Registry → Scope Resolver → Checks
                              ↓
                         LintResult → JSON
```

Phase 1 (parser, rule pipeline, deterministic checks) ends here: the
engine is a complete, offline, JSON-in/JSON-out linting system, usable
without any of the phases below it in the build order (spec §15).

**Entrypoints are unchanged since Phase 1B and stay that way** (`api.py`):
`load_spec(path) -> RuleSpec` and `lint_document(path, spec) -> LintResult`
remain two separate, explicitly-typed steps — no parameter that sniffs
whether it was handed a path or an object, no spec loading hidden inside
a lint call. A bad spec file is a configuration problem, never a lint
finding, and the two-step shape is what keeps that distinction visible
at the call site.

**Error taxonomy** (`errors.py`, `rules/errors.py`, `api.py`) — three
kinds, kept strictly distinct:

| Category | Raised by | Example |
|---|---|---|
| `InputError` | `lint_document` (via `parse_docx`) | missing file, wrong extension, corrupt archive |
| `SpecError` (= `RuleSpecError`, Phase 1B, reused unchanged) | `load_spec` | invalid YAML, unknown check, malformed rule, duplicate id |
| *(not an exception)* `LintResult.rule_errors` | `lint_tree` | a check raises something other than `NotImplementedError` |

`InputError` is new in Phase 1D, but it doesn't replace anything: the
parser's existing `DocxParseError` (and its `DocumentNotFoundError`/
`InvalidDocxError` subclasses, Phase 1A) now inherit from it, so those
failures *are* `InputError`s without any wrapping — a caller outside the
engine catches the one taxonomy-level name instead of needing to know
the parser has its own hierarchy underneath it. `SpecError` is
`rules.errors.RuleSpecError` re-exported under that name from the
top-level package (`rules/errors.py` itself is untouched) — the same
"reuse, don't rename" reasoning.

A rule execution failure is deliberately **not** a fourth exception
type. `lint_tree`'s per-rule loop now has three outcomes instead of two:
`NotImplementedError` still means `check_not_implemented` (a skip); any
*other* exception is caught, recorded in `LintResult.rule_errors` with
the rule id and message, and evaluation continues with the next rule —
one broken check must never take down an otherwise-complete report, but
it must never be silent either. `LintResult.status` becomes
`completed_with_errors` whenever `rule_errors` is non-empty, `completed`
otherwise. This is a broad `except Exception` by design, at exactly one
place in the codebase (`api.py`) — an intentional isolation boundary
between "rules I don't control the correctness of" and everything else,
not a general license to swallow exceptions elsewhere.

**`LintResult` is a complete, self-describing report** (`lint_result.py`),
serialized one-way to JSON via the existing generic `model.serialize.to_dict`
(no deserializer — this schema is an output contract, not a persistence
format). Top-level shape, locked by golden-file tests
(`tests/expected/*.json`, `tests/test_lint.py`):

```json
{
  "schema_version": "1.0",
  "engine_version": "0.1.0",
  "spec_version": "2.0.0",
  "template_id": "ieee-conference",
  "template_name": "IEEE Conference",
  "document": { "filename": "...", "file_hash": "...", "block_count": 0 },
  "status": "completed",
  "summary": { "errors": 0, "warnings": 0, "total": 0, "skipped": 0, "rule_errors": 0 },
  "issues": [ ],
  "skipped_rules": [ ],
  "rule_errors": [ ]
}
```

`schema_version` and `engine_version` are separate constants
(`_version.py`): a check bugfix bumps one, a new top-level JSON field
bumps the other — conflating them would make a persisted report's shape
impossible to pin independently of the engine build that produced it
(relevant once Phase 3 persists these). `document.file_hash` is the one
field `lint_tree` cannot populate — it only ever sees an already-parsed
`Document`, never the source file's bytes — so `lint_tree` leaves it
`None` and `lint_document` (which does read the file, once, after a
successful parse) patches it in via `dataclasses.replace` afterward,
without `lint_tree`'s signature changing at all.

**`specs/*.yaml` gained two required top-level fields**: `template_id`
and `template_name`. Through Phase 1C, `template_id` was derived from
the spec file's own filename stem; Phase 1D makes it an explicit,
validated field instead (`rules/loader.py`), because the CLI's
`--template` resolution needs a real field to index by, not a filename
convention a rename could silently break. `template_id` is the
canonical, filename-derived form (`"ieee-conference"`,
`"elsevier-generic"`) — Phase 2 adds an optional `aliases: [...]` list
per spec (short forms like `"ieee"`/`"elsevier"`) so both the full name
and the short form work as `--template` values without the loader
having to guess which one a given string is.

**Specs as package data, not a working-directory-relative path (Phase
2, blocking fix).** Through Phase 1D, `--template` resolution defaulted
to scanning `./specs`, resolved against the process's current working
directory. That works from a repo-root shell and breaks the moment
`paperlint_engine` is imported from anywhere else — a FastAPI process,
a Celery worker, an installed wheel with no `specs/` sibling directory
at all. Fixed by moving the shipped specs *inside* the installed
package (`src/paperlint_engine/specs/*.yaml`) and loading them via
`importlib.resources.files("paperlint_engine").joinpath("specs")` +
`as_file(...)` (`cli.py`) — resolution no longer depends on where the
process happens to be running, only on the package being importable.
`--specs-dir` remains as an explicit override for pointing `--template`
at a directory of custom specs instead of the bundled ones; `--spec`
is unaffected either way — it always accepted (and still accepts) an
arbitrary external path, bundled or not. Proven, not just asserted: a
CLI test invokes `paperlint` with `cwd` set to a `tmp_path` that is
provably not the repo root (`test_cli.py`).

**Template alias resolution** (`rules/discovery.py`'s
`discover_templates(specs_dir) -> dict[str, Path]`) is a separate,
lightweight pass from `load_spec` — deliberately not a full validate-
and-parse of every file in a directory just to answer "what templates
exist." It peeks at each `*.yaml`'s `template_id` and `aliases` only,
indexes every identifier (canonical id *and* every alias) to that
file's path, and raises `RuleSpecError` at discovery time if two
different files claim the same identifier — never a silent
last-one-wins. A file that fails even this lightweight peek (bad YAML,
missing `template_id`) is silently excluded from the menu; its own
errors surface in full once someone actually selects the template it
would have offered, via the normal `load_spec` path.

**CLI (`cli.py`, `python -m paperlint_engine` / the `paperlint` console
script, `pyproject.toml`'s `[project.scripts]`).** `argparse` only — no
third-party CLI dependency, matching the "runs offline from a shell with
nothing but a file path" claim at the one place a user directly touches
it. `--template`/`--spec` are mutually exclusive and one is required for
every output mode, including `html` (below); `--template <id-or-alias>`
resolution is data-driven (`discover_templates`, see above) — adding a
template is adding a YAML file, never a code change. `--output text`
(default) groups issues by section for a human; `--output json` writes
exactly one JSON document to stdout and nothing else, with every
diagnostic (errors, the human-readable summary) redirected to stderr, so
stdout stays machine-parseable in that mode; `--output html` (Phase 2)
writes `render_html`'s fragment for the parsed document and nothing
else — see below.

#### `render_html` (Phase 2 / Prompt 0)

```python
render_html(document: Document) -> str
```

The engine's third public function, alongside `load_spec`/
`lint_document` (`render.py`, re-exported from the top-level package).
Turns a parsed `Document` into a structural HTML fragment so a frontend
can map an issue's `location.block_id` onto a real DOM node via
`[data-block-id="..."]` — without the engine knowing anything about
HTTP, React, or how the fragment gets displayed. Stays inside the same
boundary as the rest of the engine: stdlib `html.escape` only, no new
dependency, no HTTP, no web framework.

Contract, in brief (`render.py`'s own module docstring has the full
version): every block gets `data-block-id`; `<section
data-section-path="...">` wrappers are reconstructed from each block's
flat `section_path` by walking in document order and opening/closing
on the longest common prefix (the model itself has no nested section
container — see the parser section above); headings map to `<h1>`–
`<h6>` by level (Title, level 0, is `<h1>`); a `Caption` is nested as
`<figcaption>`/`<caption>` inside its figure/table's own element rather
than rendered standalone (safe — no check ever anchors an issue at a
caption's own `block_id`, only at its figure/table's); no `<img>` is
emitted, since the parser never extracts image bytes or a servable URL;
no CSS, no `<style>`, no inline `style="..."`, no `<script>`, no
`<html>`/`<head>`/`<body>` wrapper — a fragment, not a page.
Deterministic and golden-file-locked (`tests/expected/ieee-invalid.html`),
same pattern as the JSON report. `--output html` requires
`--template`/`--spec` like every other output mode for a uniform
argument surface, but no rule ever runs for it — exit code is always 0
unless the input file itself can't be read (2).

**Exit codes**, checked in this precedence order (worse condition wins):

| Code | Meaning |
|---|---|
| `0` | No issues found |
| `1` | Lint issues found |
| `2` | Input or spec error (raised before any `LintResult` exists) |
| `3` | Completed, but `rule_errors` is non-empty |

A degraded report (3) outranks a clean list of findings (1), which
outranks nothing to report (0) — an incomplete result is worse than a
complete one with violations in it.

**`examples/`** is generated by the same `generate_fixtures.py` builders
that produce `ieee-valid.docx`/`ieee-invalid.docx` (saved under
different names) — never hand-authored, so the CLI demo files can never
drift from what the test suite itself asserts against.

### Worker (`worker/`)

Celery tasks. Fetches the file from storage, calls `lint_document`,
persists the result. Deliberately thin — it orchestrates, it never
reimplements or overrides an engine decision. It does not import
`apps/api`: the worker and the API each get their own minimal storage
client against the same S3-compatible API, so the worker never
depends on the API's auth/persistence internals.

### Storage

MinIO in local development, an S3-compatible provider (R2, S3) when
deployed — same API, so switching is a configuration change, not an
architectural one. Uploaded documents are never stored in the Git
repository or the database; only a `storage_key` pointer is persisted.

### Database (PostgreSQL + SQLAlchemy/Alembic)

```text
User ──< Project ──< Version ──< Report ──< Issue
```

`reports.engine_version` and `reports.spec_version` trace every report
back to the exact engine build and ruleset that produced it. Rule specs
themselves live in `packages/engine/src/paperlint_engine/specs/` as
versioned files (package data, see above), never in the database.
`issues` mirrors the engine's location model exactly (`block_id`,
`paragraph_index`, `section_path`) so the frontend can navigate without
translation, and indexes `(report_id, rule_id)` /
`(report_id, section_path)` for the cross-version "9 resolved, 1 new"
comparison, which keys on `(rule_id, section_path)` rather than
`block_id` — block IDs are stable within a version's parse, not across
re-uploads.

### Redis / Celery

Redis is both the Celery broker/result backend and, in Phase 7, the
content-hash cache for LLM responses. Celery exists because parsing and
linting a long paper cannot fit inside an HTTP request/response cycle.

### LLM (`packages/engine/llm/`)

Optional and last (Phase 7). Deterministic-first is a hard rule (see
spec §5.2): the product must be complete and correct with the LLM layer
entirely disabled. When disabled or its provider is unreachable,
`lint_document` still returns a full deterministic result — nothing
downstream can distinguish "LLM off" from "LLM briefly down." An LLM
check receives only the minimum relevant text (one section, never the
whole paper) and is never used for something a deterministic check
could verify — margins, counts, and matches are not judgment calls.

## Why the deterministic engine is isolated

Two forces point at the same design: correctness and reuse. An LLM
cannot reliably count words, measure a margin, or verify citation
order — it will confidently produce a plausible-sounding wrong answer,
and the entire value of the product is that every issue is
mechanically verifiable and reproducible run to run. Isolating the
engine from the web/db/queue stack also means it can be developed,
fixture-tested, and trusted independently of whether the rest of the
system is even running — `pytest packages/engine/tests` is a complete
correctness signal on its own, with nothing to mock except an LLM
provider that isn't even in the deterministic path.
