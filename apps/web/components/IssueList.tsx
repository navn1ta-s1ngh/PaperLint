import type { Issue } from "@/lib/types";
import { IssueItem } from "@/components/IssueItem";

// Groups issues by location.sectionPath, preserving document order: a
// section's position in the list is determined by where its first issue
// appears, and issues within a section keep their original (paragraph)
// order. This mirrors the engine CLI's text-output grouping, where
// issues are clustered under their section heading in document order.
function groupBySection(issues: Issue[]): Array<[string, Issue[]]> {
  const order: string[] = [];
  const groups = new Map<string, Issue[]>();

  for (const issue of issues) {
    const section = issue.location.sectionPath;
    if (!groups.has(section)) {
      groups.set(section, []);
      order.push(section);
    }
    groups.get(section)!.push(issue);
  }

  return order.map((section) => [section, groups.get(section)!]);
}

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

  const sections = groupBySection(issues);

  return (
    <div className="flex flex-col gap-6">
      {sections.map(([sectionPath, sectionIssues]) => (
        <section key={sectionPath}>
          <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
            {sectionPath}
          </h2>
          <ul className="divide-y divide-gray-200">
            {sectionIssues.map((issue) => (
              <IssueItem key={issue.id} issue={issue} onNavigate={onNavigate} />
            ))}
          </ul>
        </section>
      ))}
    </div>
  );
}
