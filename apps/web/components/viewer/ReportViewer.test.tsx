import { describe, expect, it } from "vitest";
import { readFileSync } from "fs";
import path from "path";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ReportViewer } from "./ReportViewer";
import type { LintReport } from "@/lib/report/types";

// Integration tests exercised against the real committed fixtures (not
// mocks) -- the same files `loadReport`/`loadDocumentHtml` serve in the
// app.
const FIXTURES_DIR = path.join(__dirname, "..", "..", "fixtures");

function readReport(name: string): LintReport {
  return JSON.parse(readFileSync(path.join(FIXTURES_DIR, name), "utf-8")) as LintReport;
}
function readHtml(name: string): string {
  return readFileSync(path.join(FIXTURES_DIR, name), "utf-8");
}

describe("ReportViewer — empty state (valid fixture)", () => {
  it("shows zero issues but still surfaces the skipped LLM rule", () => {
    const report = readReport("sample-report-valid.json");
    const html = readHtml("sample-document-valid.html");
    render(<ReportViewer report={report} documentHtml={html} />);

    expect(screen.getByText(/no issues found/i)).toBeInTheDocument();
    expect(screen.getByText("Skipped rules (1)")).toBeInTheDocument();
    expect(screen.getByText("IEEE-ABS-002")).toBeInTheDocument();
    // rule_errors is empty in this fixture -- the panel must not render.
    expect(screen.queryByText(/rule errors/i)).not.toBeInTheDocument();
  });
});

describe("ReportViewer — navigation against the real invalid fixture", () => {
  it("clicking an issue highlights its block and groups co-located issues in the list", async () => {
    const user = userEvent.setup();
    const report = readReport("sample-report.json");
    const html = readHtml("sample-document.html");
    render(<ReportViewer report={report} documentHtml={html} />);

    // p-2 carries 3 real issues: IEEE-CIT-FORMAT-001, IEEE-FMT-FONT-001,
    // IEEE-FMT-SIZE-001.
    const target = screen.getByText("IEEE-CIT-FORMAT-001").closest("button")!;
    await user.click(target);

    expect(target).toHaveAttribute("aria-pressed", "true");

    const documentPane = screen.getByTestId("document-pane");
    const highlighted = documentPane.querySelector(".outline-amber-500");
    expect(highlighted).not.toBeNull();
    expect(highlighted).toHaveAttribute("data-block-id", "p-2");

    // The other two issues on the same block should be soft-highlighted
    // ("grouped"), not bold-active.
    const fontIssue = screen.getByText("IEEE-FMT-FONT-001").closest("button")!;
    expect(fontIssue).toHaveAttribute("aria-pressed", "false");
    expect(fontIssue.className).toContain("bg-amber-50/60");
  });

  it("clicking a block in the document selects all issues anchored on it (two-way selection)", async () => {
    const user = userEvent.setup();
    const report = readReport("sample-report.json");
    const html = readHtml("sample-document.html");
    render(<ReportViewer report={report} documentHtml={html} />);

    const documentPane = screen.getByTestId("document-pane");
    const p2 = within(documentPane).getByText((_, el) => el?.getAttribute("data-block-id") === "p-2");
    await user.click(p2);

    // No single issue should be the bold "active" one -- the click came
    // from the document, not a specific list item -- but all three
    // co-located issues should read as selected in the list.
    for (const ruleId of ["IEEE-CIT-FORMAT-001", "IEEE-FMT-FONT-001", "IEEE-FMT-SIZE-001"]) {
      const card = screen.getByText(ruleId).closest("button")!;
      expect(card).toHaveAttribute("aria-pressed", "false");
      expect(card.className).toContain("bg-amber-50/60");
    }
  });

  it("clicking a document-level finding does not highlight anything in the document pane", async () => {
    const user = userEvent.setup();
    const report = readReport("sample-report.json");
    const html = readHtml("sample-document.html");
    render(<ReportViewer report={report} documentHtml={html} />);

    const card = screen.getByText("IEEE-SEC-INTRODUCTION").closest("button")!;
    await user.click(card);
    expect(card).toHaveAttribute("aria-pressed", "true");

    const documentPane = screen.getByTestId("document-pane");
    expect(documentPane.querySelector(".outline-amber-500")).toBeNull();
    expect(documentPane.querySelector(".outline-sky-500")).toBeNull();
  });
});
