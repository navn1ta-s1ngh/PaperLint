import type { Issue } from "@/lib/types";
import { SeverityBadge } from "@/components/SeverityBadge";

export function IssueItem({
  issue,
  onNavigate,
}: {
  issue: Issue;
  onNavigate?: (blockId: string) => void;
}) {
  return (
    <li className="flex flex-col gap-1 border-b border-gray-200 py-3">
      <div className="flex items-center gap-2">
        <SeverityBadge severity={issue.severity} />
        <span className="text-sm font-medium">{issue.ruleId}</span>
        <span className="text-xs text-gray-500">{issue.location.sectionPath}</span>
      </div>
      <button
        type="button"
        className="text-left text-sm text-gray-900 hover:underline"
        onClick={() => onNavigate?.(issue.location.blockId)}
      >
        {issue.message}
      </button>
      <span className="text-xs text-gray-500">{issue.source}</span>
    </li>
  );
}
