// TypeScript mirror of the engine's `LintResult` JSON schema (Phase
// 2.5). Field names are kept identical to the wire JSON -- snake_case,
// no renaming -- because this viewer reads the engine's static JSON
// output directly (see `data-source.ts`), unlike `apps/web/lib/types.ts`
// (a *separate*, pre-existing Phase 4 scaffold built against a
// not-yet-implemented FastAPI backend that reshapes fields to
// camelCase). Do not merge the two: that file describes a future wire
// contract with a database-backed API; this one describes the engine's
// actual, already-real `LintResult` shape, golden-file-locked at
// `packages/engine/tests/expected/ieee-invalid.json` and defined in
// `packages/engine/src/paperlint_engine/lint_result.py` / `issues.py` /
// `model/location.py`.
//
// Field order below matches declaration order in the Python
// dataclasses, which is itself the JSON key order (see
// `LintResult`'s own docstring) -- not load-bearing for TS, but kept
// for easy side-by-side comparison against the Python source.

export type Severity = "error" | "warning";

export type EngineSource = "deterministic" | "llm";

export type LintStatus = "completed" | "completed_with_errors";

// Mirrors `SkipReason` (lint_result.py). Kept as a string union rather
// than a TS enum so a JSON value the frontend doesn't yet know about
// still type-checks as `string` via the fallback branch below -- a new
// skip reason added engine-side should never be a frontend build
// break.
export type SkipReason =
  | "llm_not_implemented"
  | "scope_not_found"
  | "check_not_implemented"
  | "no_references"
  | (string & {});

export interface IssueLocation {
  block_id: string;
  paragraph_index: number;
  section_path: string;
}

export interface Issue {
  rule_id: string;
  severity: Severity;
  engine_source: EngineSource;
  location: IssueLocation;
  message: string;
  source: string;
  suggestion: string | null;
  // Check-specific supplementary data (issues.py: "e.g. word_count's
  // actual count"). `reason` is a metadata key `required_section`
  // issues carry ("missing" | "empty") -- see resolve-locations.ts for
  // why that specific key matters to navigation.
  metadata: Record<string, unknown> | null;
}

export interface SkippedRule {
  rule_id: string;
  reason: SkipReason;
}

export interface RuleError {
  rule_id: string;
  error: string;
}

export interface DocumentInfo {
  filename: string;
  file_hash: string | null;
  block_count: number;
}

export interface LintSummary {
  errors: number;
  warnings: number;
  total: number;
  skipped: number;
  rule_errors: number;
}

export interface LintReport {
  schema_version: string;
  engine_version: string;
  spec_version: string;
  template_id: string;
  template_name: string;
  document: DocumentInfo;
  status: LintStatus;
  summary: LintSummary;
  issues: Issue[];
  skipped_rules: SkippedRule[];
  rule_errors: RuleError[];
}
