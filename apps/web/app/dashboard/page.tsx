// Project list + upload entry point. Backed by apps/api's projects router,
// which is Phase 4 work (spec §15) -- this page establishes the route and
// component wiring only.

import { UploadZone } from "@/components/UploadZone";

export default function DashboardPage() {
  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-6 p-8">
      <h1 className="text-xl font-semibold">Dashboard</h1>
      <UploadZone />
      <p className="text-sm text-gray-500">Project list is not implemented yet.</p>
    </main>
  );
}
