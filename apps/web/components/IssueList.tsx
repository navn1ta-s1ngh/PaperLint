import type { Issue } from "@/lib/types";
import { IssueItem } from "@/components/IssueItem";

export function IssueList({
  issues,
  onNavigate,
}: {
  issues: Issue[];
  onNavigate?: (blockId: string) => void;
}) {
  if (issues.length === 0) {
    return <p className="text-sm text-gray-500">No issues.</p>;
  }

  return (
    <ul className="divide-y divide-gray-200">
      {issues.map((issue) => (
        <IssueItem key={issue.id} issue={issue} onNavigate={onNavigate} />
      ))}
    </ul>
  );
}
