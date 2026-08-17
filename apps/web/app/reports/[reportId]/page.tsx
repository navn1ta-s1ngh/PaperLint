// The core reading experience: issue list beside the document viewer,
// click-to-navigate via block_id (spec §7.4). Backed by apps/api's
// reports router, Phase 5 (spec §15).

import { DocumentViewer } from "@/components/DocumentViewer";
import { IssueList } from "@/components/IssueList";

export default function ReportPage({ params }: { params: { reportId: string } }) {
  return (
    <main className="mx-auto grid max-w-6xl grid-cols-[minmax(0,1fr)_minmax(0,2fr)] gap-6 p-8">
      <div>
        <h1 className="mb-4 text-xl font-semibold">Report {params.reportId}</h1>
        <IssueList issues={[]} />
      </div>
      <DocumentViewer />
    </main>
  );
}
