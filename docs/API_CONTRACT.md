# API Contract

Frozen before Phase 3 (backend) and Phase 2.5 (viewer) begin, so both
build against the same shapes without coordinating live. Whichever
track hits a place where this contract is wrong or incomplete updates
this document and says so in its own report — it never diverges
silently, and this file, not the memory of either track, is the source
of truth once both are done.

**Status as of Phase 3's completion: every endpoint below is
`status: implemented`.** Backed by real auth (JWT access/refresh with
rotation + reuse detection), Postgres persistence (SQLAlchemy + Alembic),
MinIO/S3 presigned uploads, and synchronous analysis via
`packages/engine`. No divergences from this contract were needed to
build it — the two issues flagged in the Phase 3 brief (the reports
router reshaping issues instead of passing `LintResult` through
verbatim, and the upload flow being split across two endpoints instead
of the one this document already specified) were both bugs in the
*scaffold*, not in this contract; both are fixed and this document was
already correct. See the Phase 3 report for the full account.

## Conventions

- Base path: `/api/v1` (all paths below are relative to it).
- Request/response bodies are JSON; `Content-Type: application/json`
  except the presigned upload PUT itself, which goes straight to
  object storage, never through the API.
- Timestamps are ISO 8601 UTC (`2026-08-22T00:00:00Z`).
- IDs are UUIDv4 strings unless noted.
- Auth: access token via httpOnly cookie (see **Auth** below) on every
  route under **Protected routes**. No `Authorization: Bearer` header
  scheme — cookies only, so a stolen token can't be replayed from a
  script that merely reads response bodies.

## Error envelope

Every non-2xx response, from every route, uses exactly one shape:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "email is not a valid address"
  }
}
```

| HTTP status | `code` | Meaning |
|---|---|---|
| 400 | `VALIDATION_ERROR` | Malformed request body/query (includes engine `InputError` — a bad/corrupt uploaded document). |
| 401 | `UNAUTHENTICATED` | Missing, expired, or invalid access token. |
| 401 | `REFRESH_REUSE_DETECTED` | A replayed (already-rotated) refresh token was presented — the whole token family is invalidated; the client must log in again. |
| 403 | `FORBIDDEN` | Authenticated, but the resource belongs to a different user. |
| 404 | `NOT_FOUND` | No resource with that id (or a project/version/report id that exists but isn't the caller's — same code as a truly absent id, deliberately: existence of another user's resource is never revealed by the error code). |
| 409 | `CONFLICT` | E.g. registering an email that's already taken. |
| 413 | `PAYLOAD_TOO_LARGE` | Upload exceeds the configured size limit. |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | Upload content type isn't `.docx`. |
| 500 | `SPEC_ERROR` | A shipped rule spec failed to load — a server bug (a bad spec should never reach production), not a client mistake. Mirrors the engine's `SpecError`. |
| 500 | `INTERNAL_ERROR` | Anything else unexpected. |

## `LintResult` passthrough (the one hard rule)

`GET /reports/{id}` returns the engine's `LintResult` **verbatim**
under a `result` key — the exact same JSON shape `paperlint --output
json` prints, produced by the exact same `model.serialize.to_dict`
(`packages/engine`). Never reshaped, renamed, or flattened: no
per-issue database row gets remapped into a different field-name
convention on the way out. This is deliberate for two reasons:

1. The engine's `tests/expected/*.json` golden files are already the
   authoritative schema. Reshaping in the API would mean maintaining
   *two* schemas that have to be kept in sync by hand.
2. `apps/web`'s viewer (Phase 2.5) is built against the CLI's own
   `--output json` file (`apps/web/fixtures/sample-report.json`). If
   the API reshaped the result, the viewer would need two different
   parsers depending on where the JSON came from.

Server metadata (`report_id`, `version_id`, `status`, `started_at`,
`completed_at`) sits *alongside* `result`, never merged into it — see
the shape under `GET /reports/{id}` below.

---

## `POST /auth/register`

**Status:** implemented

```json
// request
{ "email": "user@example.com", "password": "..." }
```

```json
// 201
{ "id": "uuid", "email": "user@example.com", "created_at": "..." }
```

Errors: `VALIDATION_ERROR` (400, weak password / bad email),
`CONFLICT` (409, email taken).

## `POST /auth/login`

**Status:** implemented

```json
// request
{ "email": "user@example.com", "password": "..." }
```

```json
// 200 — access + refresh tokens set as httpOnly, Secure, SameSite=Lax cookies
{ "id": "uuid", "email": "user@example.com" }
```

Errors: `VALIDATION_ERROR` (400, wrong credentials — deliberately the
same code/message whether the email doesn't exist or the password is
wrong, never distinguishing the two).

## `POST /auth/refresh`

**Status:** implemented

No body — reads the refresh cookie. Rotates it: issues a new
access+refresh pair, invalidates the old refresh token. Presenting an
already-rotated (reused) refresh token invalidates the entire token
family and responds `REFRESH_REUSE_DETECTED` (401) — the strongest
signal available that a refresh token has leaked.

```json
// 200
{ "id": "uuid", "email": "user@example.com" }
```

## `POST /auth/logout`

**Status:** implemented

Clears both cookies and revokes the current refresh token server-side.

```json
// 204 no content
```

---

## Protected routes

Every route below requires a valid access-token cookie
(`UNAUTHENTICATED`, 401, otherwise) and only ever returns/mutates
resources owned by the authenticated user (`FORBIDDEN` is not actually
used for cross-user access — see `NOT_FOUND` in the error table above).

## `GET /projects`

**Status:** implemented

```json
// 200
{
  "projects": [
    { "id": "uuid", "title": "...", "template_id": "ieee-conference", "created_at": "..." }
  ]
}
```

## `POST /projects`

**Status:** implemented

```json
// request
{ "title": "My Paper", "template_id": "ieee-conference" }
```

`template_id` must resolve against the engine's bundled templates
(canonical id or alias — see `ARCHITECTURE.md`'s template-alias
section); an unknown value is `VALIDATION_ERROR` (400).

```json
// 201
{ "id": "uuid", "title": "My Paper", "template_id": "ieee-conference", "created_at": "..." }
```

## `GET /projects/{id}`

**Status:** implemented

```json
// 200
{
  "id": "uuid",
  "title": "My Paper",
  "template_id": "ieee-conference",
  "created_at": "...",
  "versions": [
    { "id": "uuid", "version_no": 1, "uploaded_at": "..." }
  ]
}
```

Errors: `NOT_FOUND` (404).

## `POST /projects/{id}/versions`

**Status:** implemented

Registers a new version slot and returns a presigned PUT URL — the
client uploads the `.docx` directly to object storage, never through
the API process. `version_no` is `1 + max(existing version_no for this
project)`.

```json
// request
{ "filename": "manuscript.docx", "content_type": "application/vnd.openxmlformats-officedocument.wordprocessingml.document" }
```

```json
// 201
{
  "version_id": "uuid",
  "version_no": 3,
  "upload_url": "https://minio.local/...",
  "upload_method": "PUT",
  "expires_at": "..."
}
```

Server validates declared `content_type`/size limit before issuing the
URL, but the authoritative check is still server-side after upload
(never trust the client) — `POST /versions/{id}/analyze` re-validates
by attempting to parse the downloaded file and mapping a parse failure
to `VALIDATION_ERROR`. Errors: `VALIDATION_ERROR` (400, bad content
type), `NOT_FOUND` (404, project).

## `POST /versions/{id}/analyze`

**Status:** implemented

Downloads the uploaded file from storage, calls the engine's
`lint_document(path, spec)`, persists a `Report` + its `Issue` rows
(and `skipped_rules`/`rule_errors`). **Synchronous in Phase 3** — the
request blocks until linting completes; moving this onto a Celery
queue is Phase 4's job, and the analysis call is kept isolated in one
service function specifically so that move only touches one place.

```json
// 202 — synchronous today, 202 reserved because Phase 4 makes this genuinely async
{ "report_id": "uuid", "version_id": "uuid", "status": "running" }
```

Errors: `VALIDATION_ERROR` (400, engine `InputError` — corrupt/missing
upload), `SPEC_ERROR` (500, engine `SpecError` — a bad shipped spec is
a server bug), `NOT_FOUND` (404, version).

## `GET /reports/{id}`

**Status:** implemented

```json
// 200
{
  "report_id": "uuid",
  "version_id": "uuid",
  "status": "completed",
  "started_at": "...",
  "completed_at": "...",
  "result": {
    "schema_version": "1.0",
    "engine_version": "0.1.0",
    "spec_version": "2.0.0",
    "template_id": "ieee-conference",
    "template_name": "IEEE Conference",
    "document": { "filename": "...", "file_hash": "...", "block_count": 0 },
    "status": "completed",
    "summary": { "errors": 0, "warnings": 0, "total": 0, "skipped": 0, "rule_errors": 0 },
    "issues": [],
    "skipped_rules": [],
    "rule_errors": []
  }
}
```

`status` (top-level) tracks the *job*: `running` | `completed` |
`failed`. `result.status` is the engine's own `LintStatus` (`completed`
| `completed_with_errors`) and only appears once the job itself is
`completed` — see the passthrough rule above. `result` is `null` while
`status` is `running`. Errors: `NOT_FOUND` (404).

## `GET /projects/{id}/compare?from={version_id}&to={version_id}`

**Status:** implemented

Compares the two versions' most recent reports on **`(rule_id,
section_path)`** — deliberately never `block_id`, which is only stable
within one parse, not across versions (a re-upload is a fresh parse
with fresh block IDs; see `ARCHITECTURE.md`). Getting this wrong
produces a comparison that looks plausible and is meaningless.

```json
// 200
{
  "from": { "version_id": "uuid", "report_id": "uuid" },
  "to": { "version_id": "uuid", "report_id": "uuid" },
  "resolved": [ /* Issue objects present in `from`, absent in `to` */ ],
  "new": [ /* Issue objects absent in `from`, present in `to` */ ],
  "persisting": [ /* Issue objects present in both, keyed by (rule_id, section_path) */ ]
}
```

Each array holds full `Issue` objects (the engine's own shape, same as
inside `result.issues` above) — not ids requiring a second fetch.
Errors: `NOT_FOUND` (404, either version or a version with no completed
report yet).
