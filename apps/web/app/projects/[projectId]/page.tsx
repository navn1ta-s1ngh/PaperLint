// A single project: its versions and the option to upload a new one.
// Backed by apps/api's projects/documents routers, Phase 4 (spec §15).

export default function ProjectPage({ params }: { params: { projectId: string } }) {
  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-4 p-8">
      <h1 className="text-xl font-semibold">Project {params.projectId}</h1>
      <p className="text-sm text-gray-500">Version list is not implemented yet.</p>
    </main>
  );
}
