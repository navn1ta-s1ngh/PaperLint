"use client";

import { useMemo, useState } from "react";
import type { LintReport } from "@/lib/report/types";
import { resolveIssueLocations } from "@/lib/report/resolve-locations";
import { SummaryBar } from "./SummaryBar";
import { DocumentPane } from "./DocumentPane";
import { IssueList } from "./IssueList";
import { SkippedRulesPanel } from "./SkippedRulesPanel";
import { RuleErrorsPanel } from "./RuleErrorsPanel";

// The top-level orchestrator: owns the one piece of state that ties
// DocumentPane and IssueList together (Phase 2.5 task §4, "Navigation").
// Selection is two-way -- clicking an issue selects/scrolls a block,
// clicking a highlighted block selects its issue(s) -- so both
// directions have to update the same state here rather than living
// separately in each component.
export function ReportViewer({ report, documentHtml }: { report: LintReport; documentHtml: string }) {
  const resolvedIssues = useMemo(
    () => resolveIssueLocations(report.issues, documentHtml),
    [report.issues, documentHtml],
  );

  // `activeIndex`: the specific issue the user clicked (bold ring in the
  // list). `selectedBlockId` / `approximateSectionPath`: what to
  // highlight/scroll to in the document. Clicking a block directly sets
  // `selectedBlockId` with `activeIndex` left `null` -- every issue that
  // shares the block is then shown as "selected" (soft highlight) in
  // IssueList without singling one out, since the document click didn't
  // pick a specific issue.
  const [activeIndex, setActiveIndex] = useState<number | null>(null);
  const [selectedBlockId, setSelectedBlockId] = useState<string | null>(null);
  const [approximateSectionPath, setApproximateSectionPath] = useState<string | null>(null);

  function selectIssue(index: number) {
    const item = resolvedIssues[index];
    if (!item) return;
    setActiveIndex(index);
    if (item.resolution.kind === "exact") {
      setSelectedBlockId(item.resolution.blockId);
      setApproximateSectionPath(null);
    } else if (item.resolution.kind === "approximate") {
      setSelectedBlockId(null);
      setApproximateSectionPath(item.resolution.sectionPath);
    } else {
      setSelectedBlockId(null);
      setApproximateSectionPath(null);
    }
  }

  function selectBlock(blockId: string) {
    setActiveIndex(null);
    setSelectedBlockId(blockId);
    setApproximateSectionPath(null);
  }

  return (
    <div className="flex h-full flex-col">
      <SummaryBar report={report} />
      <div className="grid min-h-0 flex-1 grid-cols-1 lg:grid-cols-[1fr_420px]">
        <div className="min-h-0 border-r border-gray-200">
          <DocumentPane
            html={documentHtml}
            selectedBlockId={selectedBlockId}
            approximateSectionPath={approximateSectionPath}
            onBlockClick={selectBlock}
          />
        </div>
        <div className="flex min-h-0 flex-col">
          <div className="min-h-0 flex-1">
            <IssueList
              resolvedIssues={resolvedIssues}
              activeIndex={activeIndex}
              selectedBlockId={selectedBlockId}
              onSelectIssue={selectIssue}
            />
          </div>
          <SkippedRulesPanel skippedRules={report.skipped_rules} />
          <RuleErrorsPanel ruleErrors={report.rule_errors} />
        </div>
      </div>
    </div>
  );
}
