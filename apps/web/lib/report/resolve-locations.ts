// Pure, DOM-free resolution of "where in the rendered document does
// this issue point" -- kept separate from `DocumentPane` so it can be
// unit-tested directly against the real committed fixture files
// (`apps/web/fixtures/sample-report.json` /
// `apps/web/fixtures/sample-document.html`) without spinning up jsdom,
// and so both `IssueList` (grouping) and `DocumentPane` (scrolling/
// highlighting) agree on the same classification.
//
// Three outcomes, per the Phase 2.5 task brief:
//
//  - "exact": `location.block_id` is a real `data-block-id` in the
//    rendered HTML. The common case -- 21 of 23 issues in the real
//    `ieee-invalid.docx` sample report resolve this way.
//  - "approximate": the block wasn't found, but `location.section_path`
//    matches (or is a descendant of) a real `<section
//    data-section-path="...">` wrapper. Not exercised by the real
//    sample data (every block_id in it resolves), so it's covered by a
//    synthetic fixture in the test file instead.
//  - "document-level": no specific spot to point at. This covers two
//    distinct situations that both real sample issues fall into:
//
//      1. `metadata.reason === "missing"` -- `required_section`
//         (packages/engine/src/paperlint_engine/checks/required_section.py)
//         anchors a *missing* section's issue at "whatever node
//         happened to be last in the document" (its own docstring's
//         phrase) -- a real, resolvable block_id, but not a real
//         location for the problem. IEEE-SEC-INTRODUCTION and
//         IEEE-SEC-KEYWORDS in the real sample data hit this: both
//         anchor at `ref-2`, the last block, purely because Introduction
//         and Index Terms don't exist at all. (`reason: "empty"` --
//         e.g. IEEE-SEC-CONCLUSION -- anchors at the section's own,
//         genuinely meaningful heading and is treated as "exact".)
//      2. The fallback of last resort: block not found *and* no
//         section match either.

import type { Issue } from "./types";

export type LocationResolution =
  | { kind: "exact"; blockId: string }
  | { kind: "approximate"; sectionPath: string }
  | { kind: "document-level" };

export interface ResolvedIssue {
  issue: Issue;
  index: number;
  resolution: LocationResolution;
}

/** Unescape the small set of entities `html.escape` (stdlib, used by
 * `render_html`) produces. Not a general HTML-entity decoder -- the
 * engine's own escaping surface is deliberately narrow (see
 * ARCHITECTURE.md's `render_html` section), so this only needs to
 * invert that. */
function unescapeEntities(value: string): string {
  return value
    .replace(/&quot;/g, '"')
    .replace(/&#x27;/g, "'")
    .replace(/&#39;/g, "'")
    .replace(/&gt;/g, ">")
    .replace(/&lt;/g, "<")
    .replace(/&amp;/g, "&");
}

export function extractBlockIds(html: string): Set<string> {
  const ids = new Set<string>();
  const re = /data-block-id="([^"]*)"/g;
  let match: RegExpExecArray | null;
  while ((match = re.exec(html)) !== null) {
    ids.add(unescapeEntities(match[1]));
  }
  return ids;
}

/** Section paths in document order, as they'd read from
 * `<section data-section-path="...">` wrappers. */
export function extractSectionPaths(html: string): string[] {
  const paths: string[] = [];
  const re = /<section[^>]*\sdata-section-path="([^"]*)"/g;
  let match: RegExpExecArray | null;
  while ((match = re.exec(html)) !== null) {
    paths.push(unescapeEntities(match[1]));
  }
  return paths;
}

/** True for a `required_section` "missing" issue -- see module docstring,
 * point 1. */
function isArbitraryAnchor(issue: Issue): boolean {
  return issue.metadata != null && issue.metadata["reason"] === "missing";
}

/** Nearest section wrapper whose path equals, or is an ancestor
 * (" > "-delimited prefix) of, `sectionPath`. "Nearest" = longest
 * matching prefix, i.e. the most specific ancestor available. */
export function nearestSectionMatch(
  sectionPath: string,
  sectionPaths: Iterable<string>,
): string | null {
  let best: string | null = null;
  for (const candidate of sectionPaths) {
    const isMatch = candidate === sectionPath || sectionPath.startsWith(`${candidate} > `);
    if (isMatch && (best === null || candidate.length > best.length)) {
      best = candidate;
    }
  }
  return best;
}

export function classifyIssue(
  issue: Issue,
  blockIds: ReadonlySet<string>,
  sectionPaths: readonly string[],
): LocationResolution {
  if (isArbitraryAnchor(issue)) {
    return { kind: "document-level" };
  }
  if (blockIds.has(issue.location.block_id)) {
    return { kind: "exact", blockId: issue.location.block_id };
  }
  const nearest = nearestSectionMatch(issue.location.section_path, sectionPaths);
  if (nearest !== null) {
    return { kind: "approximate", sectionPath: nearest };
  }
  return { kind: "document-level" };
}

export function resolveIssueLocations(issues: readonly Issue[], html: string): ResolvedIssue[] {
  const blockIds = extractBlockIds(html);
  const sectionPaths = extractSectionPaths(html);
  return issues.map((issue, index) => ({
    issue,
    index,
    resolution: classifyIssue(issue, blockIds, sectionPaths),
  }));
}
