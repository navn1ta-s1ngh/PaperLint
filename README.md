# PaperLint

A deterministic linter for research papers. Upload a `.docx` manuscript,
choose a target template (IEEE Conference or Elsevier), and get a list of
every formatting violation that would get the paper desk-rejected —
before a reviewer ever sees it.

> **PaperLint is a deterministic document-analysis engine exposed through
> a web application. It is not an LLM wrapper.** The engine parses real
> documents, evaluates versioned YAML rule specs, and produces
> reproducible output — offline, with no network access, no model
> provider, and no API key. An optional LLM layer (Phase 7) adds a small
> set of judgment-based checks on top; the product ships and demos
> without it.

Full product/architecture spec: see `ARCHITECTURE.md` for the boundary
breakdown, or the original specification document for complete detail.

## Repository structure

```text
paperlint/
├── apps/
│   ├── web/          Next.js + TypeScript + Tailwind frontend
│   └── api/           FastAPI backend: auth, persistence, job dispatch
├── packages/
│   └── engine/         THE CORE — parser, rules, checks, LLM boundary.
│                        No FastAPI/SQLAlchemy/Celery/Redis dependency.
├── worker/              Celery tasks — thin wrapper around the engine
├── specs/                Rule specs (YAML) — rules are data, not code
├── tests/integration/     Cross-service tests
├── docker-compose.yml     web, api, worker, postgres, redis, minio
└── .github/workflows/ci.yml
```

## Local setup

Requires Python 3.11+, Node 20+, and either Docker or `uv`/`npm` for a
non-containerized setup.

```bash
cp .env.example .env
```

### Option A — Docker Compose (full stack)

```bash
docker compose up --build
```

- Web: http://localhost:3000
- API: http://localhost:8000 (`/health` should return `{"status": "ok"}`)
- MinIO console: http://localhost:9001

### Option B — Run services individually

```bash
# Engine (standalone, no other services needed)
pip install -e "packages/engine[dev]"
pytest packages/engine/tests

# API
pip install -e "packages/engine"
pip install -e "apps/api[dev]"
uvicorn app.main:app --app-dir apps/api --reload
# curl http://localhost:8000/health

# Worker
pip install -e "packages/engine"
pip install -r worker/requirements.txt
celery -A worker.celery_app worker --loglevel=INFO

# Web
cd apps/web && npm install && npm run dev
```

## Try the engine on its own (no other services needed)

The engine is a complete, offline linter on its own — no database, no
queue, no web server. From the repo root:

```bash
pip install -e "packages/engine[dev]"

# Human-readable report, grouped by section
paperlint examples/invalid-paper.docx --template ieee

# JSON report on stdout only (diagnostics go to stderr)
paperlint examples/invalid-paper.docx --template ieee --output json

# Zero issues, exit code 0
paperlint examples/valid-paper.docx --template ieee

# A custom rule spec instead of a named template
paperlint examples/invalid-paper.docx --spec path/to/custom.yaml
```

Exit codes: `0` no issues, `1` issues found, `2` input/spec error, `3`
completed with rule errors (a check itself raised — see
`ARCHITECTURE.md`'s error taxonomy). `--template` resolves against
whatever `*.yaml` files are in `./specs` (override with `--specs-dir`) —
adding a template is adding a file there, no code change. See
`examples/README.md` for what `invalid-paper.docx`/`valid-paper.docx`
contain.

## Current implementation status

This repository is a **scaffold**: every architectural boundary from the
spec exists and is independently testable/importable, but almost no
product behavior is implemented yet. Specifically:

| Component | Status |
|---|---|
| DOCX parser (`parse_docx`) | **Implemented (Phase 1A)** — headings/levels, section paths, paragraphs, runs+formatting, figures, heuristic captions, tables, references, metadata, JSON serialization, deterministic |
| Rule pipeline: spec loader, load-time validation, check registry, scope resolver (section + structural scopes), `lint_tree`/`lint_document` | **Implemented (Phase 1B/1C/1D)** |
| Deterministic checks: `word_count`, `required_section`, `block_present`, `heading_structure`, `caption_position`, `citation_format`, `uncited_reference`, `undefined_citation` | **Implemented (Phase 1C)** — all 8 execute for real; no `check_not_implemented` skips in either shipped spec |
| `abstract_structure` (LLM check, lives in `packages/engine/llm/`) | Registered stub (`NotImplementedError`) — its rule is `engine: llm`, so it's always skipped (reason `llm_not_implemented`) before it would ever be called. Real implementation is Phase 7 |
| `specs/ieee-conference.yaml` (13 rules), `specs/elsevier-generic.yaml` (3 rules) | 12 of 13 IEEE rules and all 3 Elsevier rules execute for real; `template_id`/`template_name`/`spec_version` + full load-time validation |
| `LintResult` JSON report (`schema_version`, `document`, `status`, `summary`, `rule_errors`) | **Implemented (Phase 1D)** — one-way serialization, golden-file-locked schema |
| CLI (`paperlint` / `python -m paperlint_engine`) | **Implemented (Phase 1D)** — `argparse` only, data-driven `--template` resolution, text/JSON output, exit codes 0-3 |
| Golden-file tests (`tests/expected/ieee-invalid.json`, `elsevier-invalid.json`) | Implemented (Phase 1C, schema updated Phase 1D) — exact-equality comparison against real `lint_document`/CLI output |
| SQLAlchemy models (User → Project → Version → Report → Issue) | Implemented, no migrations generated, no CRUD |
| FastAPI app, `/health`, router structure | Implemented; auth/projects/documents/reports routers return `501` |
| Auth (JWT) | Not implemented |
| File upload / presigned URLs | Not implemented |
| Celery task pipeline | Stubbed (`NotImplementedError`) |
| LLM layer | Interface only — no provider, no API calls |
| Frontend routes and components | Route/component boundaries exist, no real data wiring |
| Parser fixtures (`basic-document.docx`, `structured-paper.docx`) | Authored, committed, generated via `packages/engine/tests/fixtures/generate_fixtures.py` |
| Rule-engine fixtures (`ieee-valid/invalid.docx`, `elsevier-valid/invalid.docx`) | All four authored (Phase 1C), byte-stable across regeneration; see `packages/engine/tests/fixtures/README.md` for the violation inventory |
| `examples/` (`valid-paper.docx`, `invalid-paper.docx`) | Generated (Phase 1D) from the same fixture builders — never hand-authored |

## Planned build phases

The dependency order below is fixed — each phase requires the one
before it. See the source specification for full detail per phase.

1. **Parser** — `.docx` in → structured document tree out, with block IDs and formatting metadata. Fixtures authored, parser tests passing. **Done (Phase 1A).**
2. **Deterministic engine** — check primitives, rule registry, IEEE spec, golden-file tests. `lint_document` works offline. **Done (Phase 1B/1C/1D):** rule pipeline, structural + section scope resolution, 8 deterministic checks, golden-file tests, no silent-skip gaps, complete JSON report shape, CLI.
3. **Rule abstraction proof** — Elsevier spec added; engine changes it forces are made. **Partially done:** `specs/elsevier-generic.yaml` exists and its 3 rules execute for real (Phase 1C), but it's intentionally thin — full Elsevier coverage and the abstraction stress-test are still ahead (Phase 2).
4. **Backend foundation** — auth, Postgres, projects/versions/reports/issues persistence, presigned uploads.
5. **Async + frontend** — Celery + Redis, job status, WebSocket progress, upload/issue-list/navigate UI. Product is demoable with no LLM involved.
6. **Infrastructure** — Docker Compose, CI, deployment, architecture docs.
7. **LLM layer (deferred by design)** — optional judgment-based checks, minimum-scope prompting, hash caching, graceful degradation.

**Phase 1 ends here.** Phase 1D (complete offline engine: finished
`LintResult` schema, three-way error taxonomy — input/spec/rule-errors
— and the `paperlint` CLI) is done. The engine is now a full product on
its own: `paperlint manuscript.docx --template ieee` runs entirely
offline and produces a complete JSON or text report. Next up: **Phase 2
— rule depth** (the full IEEE ruleset and the Elsevier abstraction
stress-test spec §9.3 calls for).
