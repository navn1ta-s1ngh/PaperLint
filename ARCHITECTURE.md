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
themselves live in `specs/` as versioned files, never in the database.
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
