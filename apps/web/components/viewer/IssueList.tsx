"use client";

import { useMemo, useState } from "react";
import type { Severity } from "@/lib/report/types";
import type { ResolvedIssue } from "@/lib/report/resolve-locations";
import { IssueCard } from "./IssueCard";

type SeverityFilter = "all" | Severity;

/** Groups located (exact/approximate) issues by section, preserving
 * document order by first appearance -- document-level issues are kept
 * out of this grouping entirely (see module-level split below), since
 * their `section_path` names where the anchor node happens to sit, not
 * where the problem conceptually lives. */
function groupBySection(items: ResolvedIssue[]): Array<[string, ResolvedIssue[]]> {
  const order: string[] = [];
  const groups = new Map<string, ResolvedIssue[]>();
  for (const item of items) {
    const section = item.issue.location.section_path || "(document root)";
    if (!groups.has(section)) {
      groups.set(section, []);
      order.push(section);
    }
    groups.get(section)!.push(item);
  }
  return order.map((section) => [section, groups.get(section)!]);
}

export function IssueList({
  resolvedIssues,
  activeIndex,
  selectedBlockId,
  onSelectIssue,
}: {
  resolvedIssues: ResolvedIssue[];
  activeIndex: number | null;
  selectedBlockId: string | null;
  onSelectIssue: (index: number) => void;
}) {
  const [severityFilter, setSeverityFilter] = useState<SeverityFilter>("all");

  const filtered = useMemo(
    () =>
      severityFilter === "all"
        ? resolvedIssues
        : resolvedIssues.filter((r) => r.issue.severity === severityFilter),
    [resolvedIssues, severityFilter],
  );

  const documentLevel = filtered.filter((r) => r.resolution.kind === "document-level");
  const located = filtered.filter((r) => r.resolution.kind !== "document-level");
  const sections = groupBySection(located);

  const isGrouped = (item: ResolvedIssue) =>
    item.resolution.kind === "exact" &&
    selectedBlockId !== null &&
    item.resolution.blockId === selectedBlockId &&
    item.index !== activeIndex;

  return (
    <div className="flex h-full flex-col">
      <div
        role="group"
        aria-label="Filter by severity"
        className="flex items-center gap-1 border-b border-gray-200 px-3 py-2"
      >
        {(["all", "error", "warning"] as SeverityFilter[]).map((option) => (
          <button
            key={option}
            type="button"
            aria-pressed={severityFilter === option}
            onClick={() => setSeverityFilter(option)}
            className={`rounded px-2.5 py-1 text-xs font-medium capitalize ${
              severityFilter === option
                ? "bg-gray-900 text-white"
                : "bg-gray-100 text-gray-600 hover:bg-gray-200"
            }`}
          >
            {option}
          </button>
        ))}
        <span className="ml-auto text-xs text-gray-400">
          {filtered.length} of {resolvedIssues.length}
        </span>
      </div>

      <div className="flex-1 overflow-y-auto px-3 py-3">
        {resolvedIssues.length === 0 ? (
          <p className="px-1 py-6 text-center text-sm text-gray-500">
            No issues found — this document is clean against the full ruleset.
          </p>
        ) : filtered.length === 0 ? (
          <p className="px-1 py-6 text-center text-sm text-gray-500">
            No {severityFilter}s match the current filter.
          </p>
        ) : (
          <div className="flex flex-col gap-6">
            {documentLevel.length > 0 && (
              <section>
                <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
                  Document-level findings
                </h2>
                <ul className="flex flex-col gap-1.5">
                  {documentLevel.map((item) => (
                    <IssueCard
                      key={item.index}
                      issue={item.issue}
                      index={item.index}
                      resolution={item.resolution}
                      isActive={item.index === activeIndex}
                      isGrouped={false}
                      onSelect={onSelectIssue}
                    />
                  ))}
                </ul>
              </section>
            )}
            {sections.map(([sectionPath, items]) => (
              <section key={sectionPath}>
                <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
                  {sectionPath}
                </h2>
                <ul className="flex flex-col gap-1.5">
                  {items.map((item) => (
                    <IssueCard
                      key={item.index}
                      issue={item.issue}
                      index={item.index}
                      resolution={item.resolution}
                      isActive={item.index === activeIndex}
                      isGrouped={isGrouped(item)}
                      onSelect={onSelectIssue}
                    />
                  ))}
                </ul>
              </section>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
