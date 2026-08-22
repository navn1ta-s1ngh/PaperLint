import type { Issue } from "@/lib/report/types";
import type { LocationResolution } from "@/lib/report/resolve-locations";
import { SeverityTag } from "./SeverityTag";

function locationNote(resolution: LocationResolution, issue: Issue): string | null {
  if (resolution.kind === "approximate") {
    return `Approximate location — nearest section "${resolution.sectionPath}"`;
  }
  if (resolution.kind === "document-level") {
    const missingSection = issue.metadata?.["section"];
    if (typeof missingSection === "string") {
      return `Document-level finding — "${missingSection}" section not found`;
    }
    return "Document-level finding — no specific location in the document";
  }
  return null;
}

export function IssueCard({
  issue,
  index,
  resolution,
  isActive,
  isGrouped,
  onSelect,
}: {
  issue: Issue;
  index: number;
  resolution: LocationResolution;
  /** This exact card was the one clicked (bold ring). */
  isActive: boolean;
  /** This card shares a block with the active selection (softer highlight;
   * "multiple issues on one block — highlight once, list all"). */
  isGrouped: boolean;
  onSelect: (index: number) => void;
}) {
  const note = locationNote(resolution, issue);
  const clickable = resolution.kind !== "document-level";

  return (
    <li>
      <button
        type="button"
        data-testid={`issue-card-${index}`}
        aria-pressed={isActive}
        onClick={() => onSelect(index)}
        className={`flex w-full flex-col gap-1.5 rounded-md border px-3 py-2.5 text-left transition-colors ${
          isActive
            ? "border-amber-400 bg-amber-50 ring-2 ring-amber-400"
            : isGrouped
              ? "border-amber-200 bg-amber-50/60"
              : "border-transparent hover:border-gray-200 hover:bg-gray-50"
        }`}
      >
        <div className="flex flex-wrap items-center gap-2">
          <SeverityTag severity={issue.severity} />
          <span className="font-mono text-xs font-semibold text-gray-700">{issue.rule_id}</span>
          {issue.engine_source === "llm" && (
            <span className="rounded bg-violet-100 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-violet-700">
              LLM
            </span>
          )}
          {!clickable && (
            <span className="rounded bg-gray-100 px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-gray-500">
              document-level
            </span>
          )}
        </div>
        <p className="text-sm text-gray-900">{issue.message}</p>
        <p className="text-xs text-gray-500">{issue.source}</p>
        {clickable && (
          <p className="text-xs text-gray-400">
            {issue.location.section_path || "(document root)"}
            {resolution.kind === "exact" && (
              <span className="ml-1 font-mono text-gray-400">[{resolution.blockId}]</span>
            )}
          </p>
        )}
        {note && <p className="text-xs italic text-gray-500">{note}</p>}
      </button>
    </li>
  );
}
