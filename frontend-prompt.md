# PaperLint Frontend — Parallel Implementation Brief

## Context

PaperLint is a deterministic linter for research-paper `.docx` files. A
user uploads a manuscript, picks a template (IEEE Conference / Elsevier),
and gets a list of formatting violations found by a backend engine — the
frontend never computes or interprets a rule itself, it only renders
what the API returns. Keep that invariant everywhere.

Repo: `apps/web/` (Next.js + TypeScript + Tailwind), consuming
`apps/api/` (FastAPI). **The backend is not implemented yet** — every
router beyond `/health` currently returns `501`. All tracks below build
against a frozen mock layer instead of a live backend, so no track is
blocked on another and none are blocked on backend work landing.

**This brief is split into a Foundation step (run first, alone) and 5
parallel Tracks (run simultaneously, one agent each, one git worktree
each).** The Foundation step exists specifically to remove the shared
files the tracks would otherwise fight over — read it even if you're
only assigned one track, since it defines every type and mock helper
the tracks consume.

---

## Foundation (sequential — run this before any track starts)

One agent, one pass. Produces the frozen contract every track codes
against. **No track may edit the files this step owns** — if a track
needs a shape this step didn't anticipate, it adds to `lib/types.ts`
via an additive-only change flagged for review, never a redefinition.

### Owns (creates/finalizes these files, no one else touches them)

- `apps/web/lib/types.ts` — finalize the wire types below.
- `apps/web/lib/api-client.ts` — finalize every method signature below
  (bodies may throw `NotImplementedYet` initially; signatures are the
  contract, not the implementation).
- `apps/web/lib/mock-data.ts` — new file, real mock data (see below).

### 1. Freeze `lib/types.ts`

```ts
export type Severity = "error" | "warning";
export type EngineSource = "deterministic" | "llm";
export type ReportStatus = "pending" | "running" | "completed" | "failed";

export interface IssueLocation {
  blockId: string;
  paragraphIndex: number;
  sectionPath: string;
}

export interface Issue {
  id: string;
  ruleId: string;
  severity: Severity;
  engineSource: EngineSource;
  location: IssueLocation;
  message: string;
  source: string;
  suggestion: string | null;
}

export interface Report {
  id: string;
  versionId: string;
  status: ReportStatus;
  engineVersion: string;
  specVersion: string;
  startedAt: string | null;
  completedAt: string | null;
  issues: Issue[];
}

export interface Project {
  id: string;
  title: string;
  templateId: string;
  createdAt: string;
}

export interface Version {
  id: string;
  projectId: string;
  versionNo: number;
  uploadedAt: string;
}

export interface AuthTokens {
  accessToken: string;
  tokenType: string;
}

export interface PresignedUpload {
  uploadUrl: string;
  storageKey: string;
}
```

### 2. Freeze `lib/api-client.ts` method list

Every track calls these and only these — no track adds its own `fetch`
call anywhere else in the app.

```ts
export const apiClient = {
  health: () => Promise<{ status: string }>,

  register: (email: string, password: string) => Promise<AuthTokens>,
  login: (email: string, password: string) => Promise<AuthTokens>,
  refresh: () => Promise<AuthTokens>,

  listProjects: () => Promise<Project[]>,
  getProject: (projectId: string) => Promise<Project>,
  createProject: (title: string, templateId: string) => Promise<Project>,

  presignUpload: (projectId: string) => Promise<PresignedUpload>,
  registerVersion: (projectId: string, storageKey: string, fileHash: string) => Promise<Version>,
  getVersion: (projectId: string, versionId: string) => Promise<Version>,

  getReport: (reportId: string) => Promise<Report>,
  getReportIssues: (reportId: string) => Promise<Issue[]>,
};
```

Real endpoints these map to (for when the backend lands — implement the
mapping now even though every call will 501 until then):

```
POST   /auth/register              { email, password } -> { access_token, token_type }
POST   /auth/login                 { email, password } -> { access_token, token_type }
POST   /auth/refresh               -> { access_token, token_type }

POST   /projects                   { title, template_id } -> Project
GET    /projects                   -> Project[]
GET    /projects/{project_id}      -> Project

POST   /projects/{project_id}/versions/presign
                                    -> { upload_url, storage_key }
POST   /projects/{project_id}/versions
                                    { storage_key, file_hash } -> Version
GET    /projects/{project_id}/versions/{version_id} -> Version

GET    /reports/{report_id}        -> Report (no issues array)
GET    /reports/{report_id}/issues -> Issue[]
```

### 3. Build `lib/mock-data.ts` — this is what makes parallelism work

Every track renders from this file, not from `apiClient`, until a real
backend exists. Export:

- `mockIssues: Issue[]` — generate this from real engine output, not
  invented data:
  ```bash
  pip install -e "packages/engine[dev]"
  paperlint examples/invalid-paper.docx --template ieee \
    --specs-dir packages/engine/src/paperlint_engine/specs \
    --output json
  ```
  Take that JSON's `issues` array, convert snake_case → camelCase, and
  paste it in as the literal mock array. This gives every track the
  same real 23-issue, mixed-severity, multi-section dataset.
- `mockReport: Report` — one report, `status: "completed"`, `issues: mockIssues`.
- `mockProjects: Project[]` — 2-3 fake projects, one using `templateId: "ieee"`, one `"elsevier"`.
- `mockVersions: Version[]` — 1-2 versions per mock project.
- `useMock: boolean` — read from `process.env.NEXT_PUBLIC_USE_MOCK`,
  default `true`. Every track's data-fetching should check this flag
  and fall back to `apiClient` when it's `false`, so flipping one env
  var later switches every page from mock to live without per-track
  changes.

### Handoff

Once this step is committed (or merged from its worktree), announce it
as done — every track below assumes `lib/types.ts`, `lib/api-client.ts`,
and `lib/mock-data.ts` already exist exactly as specified above.

---

## Parallel Tracks

Each track runs as an independent agent, ideally in its own git
worktree/branch, and **only edits the files listed under "Owns."**
Touching a file another track owns is the one thing that breaks the
parallelism — if you need something from a file you don't own, treat it
as already frozen per the Foundation section above, not as something to
change.

### Track 1 — Issue list & report page

**Goal:** the fastest path to something visibly real. No dependency on
any other track.

**Owns:**
- `apps/web/app/reports/[reportId]/page.tsx`
- `apps/web/components/IssueList.tsx`
- `apps/web/components/IssueItem.tsx`
- `apps/web/components/SeverityBadge.tsx`

**Build:**
- Render `mockReport.issues` via `IssueList`.
- Group issues by `location.sectionPath` (match the CLI's text-output
  grouping behavior: issues clustered under their section heading, in
  document order).
- Add a severity filter (all / errors only / warnings only).
- Wire `IssueItem`'s `onNavigate(blockId)` to a prop callback the page
  owns (e.g. local state `highlightedBlockId`) — Track 5 (Document
  Viewer) will consume that state later; you're only responsible for
  firing it correctly, not for what happens downstream.

### Track 2 — Processing status & polling

**Goal:** the pending → running → completed/failed state machine.

**Owns:**
- `apps/web/app/projects/[projectId]/versions/[versionId]/page.tsx`
- `apps/web/components/ProcessingStatus.tsx`

**Build:**
- Poll `apiClient.getReport` (or `mockReport` under the mock flag) on
  an interval until `status` is `completed` or `failed`.
- For local dev, animate through `pending → running → completed` on a
  timer against the mock so the polling UI is actually visible/testable
  without a backend.
- Redirect to `/reports/[reportId]` on `completed`; show a retry/error
  state on `failed`.

### Track 3 — Upload & project flow

**Goal:** create a project, upload a file, register a version.

**Owns:**
- `apps/web/app/dashboard/page.tsx`
- `apps/web/app/projects/[projectId]/page.tsx`
- `apps/web/components/UploadZone.tsx`

**Build:**
- Dashboard: list `mockProjects`, a "new project" form (title +
  template picker), and `UploadZone` for starting a version upload
  against a selected project.
- Project detail page: list a project's `mockVersions`, link each to
  its versions/[versionId] page (Track 2's route).
- Upload flow: on file select, simulate `presignUpload` →
  `PUT` (mock this PUT as a no-op/resolved promise under the mock flag)
  → `registerVersion`. Show progress and failure states even though
  it's mocked — the state machine is the deliverable, not a real network
  call.

### Track 4 — Auth

**Goal:** login/register forms.

**Owns:**
- `apps/web/app/login/page.tsx`
- (new) `apps/web/app/register/page.tsx` if one doesn't exist yet

**Build:**
- Login and register forms calling `apiClient.login`/`apiClient.register`
  (mocked to resolve with a fake token under the mock flag).
- Client-side validation only (required fields, email shape, password
  length) — no server-side rule ever gets duplicated here.
- On success, redirect to `/dashboard`.

### Track 5 — Document viewer

**Goal:** replace the placeholder `DocumentViewer` with something real.
**Run this one last, or expect the most rework** — there is no backend
endpoint that returns parsed document structure yet, so this track is
inherently the least specified.

**Owns:**
- `apps/web/components/DocumentViewer.tsx`
- (new) `apps/web/lib/mock-document.ts` — a small hand-authored mock
  structured document (a handful of `Heading`/`Paragraph`/`Figure`/
  `Table` blocks with `blockId`s matching some of `mockIssues`'
  `location.blockId` values, e.g. `heading-2`, `p-2`, `figure-1`,
  `table-1` — reuse the IDs already visible in the engine's real output
  from the Foundation step, don't invent unrelated ones)

**Build:**
- Render the mock document's blocks in order.
- Accept a `highlightedBlockId` prop (already on the component) and
  scroll/highlight the matching block.
- Leave an explicit `// TODO(backend): replace mock-document.ts with
  real parsed content once an endpoint exists` comment — this is a
  known, stated gap, not something to solve by inventing a new backend
  endpoint yourself.

---

## Constraints — every track must follow these

- **No linting logic in the frontend.** Never compute, validate, or
  second-guess an issue, severity, or rule result client-side.
- **`lib/api-client.ts` is the only network boundary.** No raw `fetch`
  in any component or page.
- **`lib/mock-data.ts` (and `lib/mock-document.ts` for Track 5) is the
  only source of fake data.** Don't invent ad hoc placeholder arrays
  inside a component — it fragments the mock dataset every other track
  is rendering against.
- Handle three states everywhere report data is involved: not-started,
  in-progress, error. Reports are async by design.
- Don't touch another track's "Owns" list. If a shared file
  (`types.ts`, `api-client.ts`, `mock-data.ts`) seems to need a change,
  that's a signal the Foundation step needs a follow-up pass, not that
  your track should edit it directly.

## Integration step (after all tracks finish)

One agent, sequential, after every track's worktree is ready to merge:

1. Merge Foundation first, then all 5 tracks.
2. Resolve only true conflicts — there shouldn't be any file-level
   conflicts if "Owns" boundaries were respected; if there are, that's
   a sign a track touched a file it didn't own.
3. Wire the cross-track connections the tracks intentionally deferred:
   - Track 1's `highlightedBlockId` state → Track 5's `DocumentViewer`
     prop, on the `reports/[reportId]` page.
   - Track 3's upload completion → Track 2's processing page (route to
     `/projects/[projectId]/versions/[versionId]` after a version is
     registered).
4. Flip `NEXT_PUBLIC_USE_MOCK=false` locally once/if the real backend
   is up, and smoke-test that nothing broke — this should require zero
   per-track code changes if the mock flag was respected throughout.
