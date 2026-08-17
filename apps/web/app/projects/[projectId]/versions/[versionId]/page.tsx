// A single version: its processing status and, once complete, a link to
// its report. Backed by apps/api's reports router, Phase 5 (spec §15).

import { ProcessingStatus } from "@/components/ProcessingStatus";

export default function VersionPage({
  params,
}: {
  params: { projectId: string; versionId: string };
}) {
  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-4 p-8">
      <h1 className="text-xl font-semibold">
        Version {params.versionId} — Project {params.projectId}
      </h1>
      <ProcessingStatus status="pending" />
      <p className="text-sm text-gray-500">Job status polling is not implemented yet.</p>
    </main>
  );
}
