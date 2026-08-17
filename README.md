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

## Current implementation status

This repository is a **scaffold**: every architectural boundary from the
spec exists and is independently testable/importable, but almost no
product behavior is implemented yet. Specifically:

| Component | Status |
|---|---|
| Engine document model, issue model, rule spec loader, check registry | Implemented |
| `word_count` check | Implemented (reference example) |
| `section_presence`, `caption_position`, `citation_match` checks | Stubbed (`NotImplementedError`) |
| DOCX parser (`parse_docx`) | Stubbed — **this is Phase 1** |
| `specs/ieee-conference.yaml`, `specs/elsevier-generic.yaml` | A handful of representative rules only |
| SQLAlchemy models (User → Project → Version → Report → Issue) | Implemented, no migrations generated, no CRUD |
| FastAPI app, `/health`, router structure | Implemented; auth/projects/documents/reports routers return `501` |
| Auth (JWT) | Not implemented |
| File upload / presigned URLs | Not implemented |
| Celery task pipeline | Stubbed (`NotImplementedError`) |
| LLM layer | Interface only — no provider, no API calls |
| Frontend routes and components | Route/component boundaries exist, no real data wiring |
| Fixture `.docx` files | Not authored yet — documented in `packages/engine/tests/fixtures/README.md` |

## Planned build phases

The dependency order below is fixed — each phase requires the one
before it. See the source specification for full detail per phase.

1. **Parser** — `.docx` in → structured document tree out, with block IDs and formatting metadata. Fixtures authored, parser tests passing.
2. **Deterministic engine** — check primitives, rule registry, IEEE spec, golden-file tests. `lint_document` works offline.
3. **Rule abstraction proof** — Elsevier spec added; engine changes it forces are made.
4. **Backend foundation** — auth, Postgres, projects/versions/reports/issues persistence, presigned uploads.
5. **Async + frontend** — Celery + Redis, job status, WebSocket progress, upload/issue-list/navigate UI. Product is demoable with no LLM involved.
6. **Infrastructure** — Docker Compose, CI, deployment, architecture docs.
7. **LLM layer (deferred by design)** — optional judgment-based checks, minimum-scope prompting, hash caching, graceful degradation.

We are at the start of Phase 1.
