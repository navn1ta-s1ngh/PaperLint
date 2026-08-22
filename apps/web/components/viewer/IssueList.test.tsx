import { describe, expect, it, vi } from "vitest";
import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { IssueList } from "./IssueList";
import type { ResolvedIssue } from "@/lib/report/resolve-locations";
import type { Issue } from "@/lib/report/types";

function makeIssue(overrides: Partial<Issue>): Issue {
  return {
    rule_id: "TEST-RULE",
    severity: "warning",
    engine_source: "deterministic",
    location: { block_id: "p-1", paragraph_index: 1, section_path: "Introduction" },
    message: "A test issue",
    source: "Test spec",
    suggestion: null,
    metadata: null,
    ...overrides,
  };
}

function makeResolved(items: Array<Partial<Issue>>): ResolvedIssue[] {
  return items.map((overrides, index) => {
    const issue = makeIssue(overrides);
    const resolution: ResolvedIssue["resolution"] =
      issue.metadata?.["reason"] === "missing"
        ? { kind: "document-level" }
        : { kind: "exact", blockId: issue.location.block_id };
    return { issue, index, resolution };
  });
}

describe("IssueList", () => {
  it("renders zero-issues empty state", () => {
    render(
      <IssueList resolvedIssues={[]} activeIndex={null} selectedBlockId={null} onSelectIssue={vi.fn()} />,
    );
    expect(screen.getByText(/no issues found/i)).toBeInTheDocument();
  });

  it("groups issues by section and separates document-level findings", () => {
    const resolved = makeResolved([
      { rule_id: "A", location: { block_id: "p-1", paragraph_index: 1, section_path: "Abstract" } },
      { rule_id: "B", location: { block_id: "p-2", paragraph_index: 2, section_path: "Related Work" } },
      {
        rule_id: "C",
        location: { block_id: "ref-2", paragraph_index: 9, section_path: "References" },
        metadata: { section: "Introduction", reason: "missing" },
      },
    ]);

    render(
      <IssueList
        resolvedIssues={resolved}
        activeIndex={null}
        selectedBlockId={null}
        onSelectIssue={vi.fn()}
      />,
    );

    expect(screen.getByText("Document-level findings")).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Abstract" })).toBeInTheDocument();
    expect(screen.getByRole("heading", { name: "Related Work" })).toBeInTheDocument();
    // The document-level issue's card should not show a clickable block
    // location line -- it's tagged instead.
    const docLevelCard = screen.getByTestId("issue-card-2");
    expect(within(docLevelCard).getByText("document-level")).toBeInTheDocument();
  });

  it("filters by severity", async () => {
    const user = userEvent.setup();
    const resolved = makeResolved([
      { rule_id: "ERR-1", severity: "error" },
      { rule_id: "WARN-1", severity: "warning" },
    ]);

    render(
      <IssueList
        resolvedIssues={resolved}
        activeIndex={null}
        selectedBlockId={null}
        onSelectIssue={vi.fn()}
      />,
    );

    expect(screen.getByText("ERR-1")).toBeInTheDocument();
    expect(screen.getByText("WARN-1")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "error" }));
    expect(screen.getByText("ERR-1")).toBeInTheDocument();
    expect(screen.queryByText("WARN-1")).not.toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "warning" }));
    expect(screen.queryByText("ERR-1")).not.toBeInTheDocument();
    expect(screen.getByText("WARN-1")).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "all" }));
    expect(screen.getByText("ERR-1")).toBeInTheDocument();
    expect(screen.getByText("WARN-1")).toBeInTheDocument();
  });

  it("calls onSelectIssue with the issue's index when a card is clicked", async () => {
    const user = userEvent.setup();
    const onSelectIssue = vi.fn();
    const resolved = makeResolved([{ rule_id: "A" }, { rule_id: "B" }]);

    render(
      <IssueList
        resolvedIssues={resolved}
        activeIndex={null}
        selectedBlockId={null}
        onSelectIssue={onSelectIssue}
      />,
    );

    await user.click(screen.getByTestId("issue-card-1"));
    expect(onSelectIssue).toHaveBeenCalledWith(1);
  });

  it("soft-highlights every other issue that shares the selected block (multiple issues on one block)", () => {
    const resolved = makeResolved([
      { rule_id: "A", location: { block_id: "p-2", paragraph_index: 2, section_path: "Related Work" } },
      { rule_id: "B", location: { block_id: "p-2", paragraph_index: 2, section_path: "Related Work" } },
    ]);

    render(
      <IssueList
        resolvedIssues={resolved}
        activeIndex={0}
        selectedBlockId="p-2"
        onSelectIssue={vi.fn()}
      />,
    );

    const active = screen.getByTestId("issue-card-0");
    const grouped = screen.getByTestId("issue-card-1");
    expect(active).toHaveAttribute("aria-pressed", "true");
    expect(grouped).toHaveAttribute("aria-pressed", "false");
    // Both are visibly on the amber "selected" spectrum even though only
    // one has the bold active ring.
    expect(active.className).toContain("ring-amber-400");
    expect(grouped.className).toContain("bg-amber-50/60");
  });
});
