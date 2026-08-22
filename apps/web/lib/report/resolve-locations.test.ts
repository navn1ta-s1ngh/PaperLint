import { describe, expect, it } from "vitest";
import { promises as fs } from "fs";
import path from "path";
import {
  classifyIssue,
  extractBlockIds,
  extractSectionPaths,
  resolveIssueLocations,
} from "./resolve-locations";
import type { Issue, LintReport } from "./types";

const FIXTURES_DIR = path.join(__dirname, "..", "..", "fixtures");

async function readReport(name: string): Promise<LintReport> {
  const raw = await fs.readFile(path.join(FIXTURES_DIR, name), "utf-8");
  return JSON.parse(raw) as LintReport;
}

async function readHtml(name: string): Promise<string> {
  return fs.readFile(path.join(FIXTURES_DIR, name), "utf-8");
}

describe("resolveIssueLocations against the real committed fixtures", () => {
  // This is the drift-detector the task brief calls for: if render_html
  // or the viewer's resolution logic diverges, this test (run against
  // the real generated apps/web/fixtures/* files, not mocks) fails.
  it("resolves every issue in sample-report.json to a real block or a correctly-classified document-level finding", async () => {
    const report = await readReport("sample-report.json");
    const html = await readHtml("sample-document.html");
    const resolved = resolveIssueLocations(report.issues, html);

    expect(resolved).toHaveLength(report.issues.length);
    expect(report.issues.length).toBeGreaterThan(0);

    for (const item of resolved) {
      expect(["exact", "approximate", "document-level"]).toContain(item.resolution.kind);
      // No issue in the real ieee-invalid.docx sample is fully
      // unresolvable in the "approximate" sense -- every block_id in
      // this fixture set genuinely exists in the rendered HTML. Any
      // "document-level" classification here must come from the
      // required_section "missing"-reason heuristic, not a broken
      // block reference.
      if (item.resolution.kind === "document-level") {
        expect(item.issue.metadata?.["reason"]).toBe("missing");
      }
    }

    // The two real required_section("missing") findings -- anchored at
    // the last block in the document, not a real location for the
    // missing section -- are exactly the document-level group.
    const documentLevel = resolved.filter((r) => r.resolution.kind === "document-level");
    expect(documentLevel.map((r) => r.issue.rule_id).sort()).toEqual([
      "IEEE-SEC-INTRODUCTION",
      "IEEE-SEC-KEYWORDS",
    ]);

    // Every other issue (21 of 23) resolves to a real, distinct block.
    const exact = resolved.filter((r) => r.resolution.kind === "exact");
    expect(exact).toHaveLength(report.issues.length - documentLevel.length);
    for (const item of exact) {
      if (item.resolution.kind === "exact") {
        expect(item.resolution.blockId).toBe(item.issue.location.block_id);
      }
    }

    // No issue anywhere in the real data needed the "approximate"
    // (section-prefix) fallback.
    expect(resolved.filter((r) => r.resolution.kind === "approximate")).toHaveLength(0);
  });

  it("produces zero resolved issues for the valid (zero-issue) sample", async () => {
    const report = await readReport("sample-report-valid.json");
    const html = await readHtml("sample-document-valid.html");
    expect(report.issues).toHaveLength(0);
    expect(report.summary.total).toBe(0);
    expect(resolveIssueLocations(report.issues, html)).toHaveLength(0);
    // The empty state still has a skipped rule to show (the LLM rule
    // never runs regardless of document content).
    expect(report.skipped_rules).toHaveLength(1);
    expect(report.skipped_rules[0].reason).toBe("llm_not_implemented");
  });

  it("every block_id referenced by an issue in the real fixture is a real data-block-id", async () => {
    const report = await readReport("sample-report.json");
    const html = await readHtml("sample-document.html");
    const blockIds = extractBlockIds(html);
    const nonDocumentLevel = report.issues.filter((i) => i.metadata?.["reason"] !== "missing");
    for (const issue of nonDocumentLevel) {
      expect(blockIds.has(issue.location.block_id)).toBe(true);
    }
  });
});

describe("classifyIssue -- synthetic cases", () => {
  const baseIssue: Issue = {
    rule_id: "TEST-001",
    severity: "warning",
    engine_source: "deterministic",
    location: { block_id: "p-99", paragraph_index: 3, section_path: "Related Work > Subsection" },
    message: "test",
    source: "test",
    suggestion: null,
    metadata: null,
  };

  it("classifies as exact when the block_id is present", () => {
    const blockIds = new Set(["p-99"]);
    const result = classifyIssue(baseIssue, blockIds, []);
    expect(result).toEqual({ kind: "exact", blockId: "p-99" });
  });

  it("falls back to the nearest matching section when the block is missing (missing-block fallback)", () => {
    const blockIds = new Set(["heading-1"]); // p-99 not present
    const sectionPaths = ["Related Work", "Related Work > Subsection"];
    const result = classifyIssue(baseIssue, blockIds, sectionPaths);
    expect(result).toEqual({ kind: "approximate", sectionPath: "Related Work > Subsection" });
  });

  it("picks the nearest (longest-prefix) section, not just any ancestor", () => {
    const blockIds = new Set<string>();
    const sectionPaths = ["Related Work"]; // only the shallower ancestor exists
    const result = classifyIssue(baseIssue, blockIds, sectionPaths);
    expect(result).toEqual({ kind: "approximate", sectionPath: "Related Work" });
  });

  it("classifies as document-level when neither the block nor any ancestor section can be found", () => {
    const result = classifyIssue(baseIssue, new Set(), ["Completely Different Section"]);
    expect(result).toEqual({ kind: "document-level" });
  });

  it("classifies a required_section 'missing' issue as document-level even though its anchor block_id resolves", () => {
    const missingSectionIssue: Issue = {
      ...baseIssue,
      rule_id: "IEEE-SEC-INTRODUCTION",
      metadata: { section: "Introduction", reason: "missing" },
    };
    const blockIds = new Set(["p-99"]); // the anchor block genuinely exists
    const result = classifyIssue(missingSectionIssue, blockIds, []);
    expect(result).toEqual({ kind: "document-level" });
  });

  it("keeps a required_section 'empty' issue as exact -- it anchors at a real, meaningful heading", () => {
    const emptySectionIssue: Issue = {
      ...baseIssue,
      rule_id: "IEEE-SEC-CONCLUSION",
      metadata: { section: "Conclusion", reason: "empty" },
    };
    const blockIds = new Set(["p-99"]);
    const result = classifyIssue(emptySectionIssue, blockIds, []);
    expect(result).toEqual({ kind: "exact", blockId: "p-99" });
  });
});

describe("extractBlockIds / extractSectionPaths", () => {
  it("unescapes HTML entities in section paths (e.g. '>' between nested sections)", () => {
    const html =
      '<section data-section-path="Related Work &gt; Dataset Details">' +
      '<p data-block-id="p-1">x</p></section>';
    expect(extractSectionPaths(html)).toEqual(["Related Work > Dataset Details"]);
    expect(extractBlockIds(html)).toEqual(new Set(["p-1"]));
  });
});
