// A single project: its versions and the option to upload a new one.
// Versions come from `mockVersions` (filtered by projectId) under the
// mock flag, falling back to `apiClient.getProject` when
// `NEXT_PUBLIC_USE_MOCK=false`. Each version links to its
// versions/[versionId] page (owned by Track 2 — this page only links to
// it, it does not build it).

"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { apiClient } from "@/lib/api-client";
import { mockProjects, mockVersions, useMock } from "@/lib/mock-data";
import { UploadZone } from "@/components/UploadZone";
import type { Project, Version } from "@/lib/types";

type LoadState = "loading" | "ready" | "error";

export default function ProjectPage({ params }: { params: { projectId: string } }) {
  const { projectId } = params;

  const [project, setProject] = useState<Project | null>(
    () => mockProjects.find((candidate) => candidate.id === projectId) ?? null,
  );
  const [versions, setVersions] = useState<Version[]>(() =>
    mockVersions.filter((version) => version.projectId === projectId),
  );
  const [loadState, setLoadState] = useState<LoadState>(useMock ? "ready" : "loading");
  const [loadError, setLoadError] = useState<string | null>(null);

  useEffect(() => {
    if (useMock) return;
    let cancelled = false;
    setLoadState("loading");
    apiClient
      .getProject(projectId)
      .then((fetched) => {
        if (cancelled) return;
        setProject(fetched);
        setLoadState("ready");
      })
      .catch((err) => {
        if (cancelled) return;
        setLoadError(err instanceof Error ? err.message : "Failed to load project");
        setLoadState("error");
      });
    return () => {
      cancelled = true;
    };
  }, [projectId]);

  const sortedVersions = [...versions].sort((a, b) => b.versionNo - a.versionNo);

  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-6 p-8">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-xl font-semibold">{project?.title ?? `Project ${projectId}`}</h1>
          {project && <p className="text-xs uppercase text-gray-500">{project.templateId} template</p>}
        </div>
        <Link href="/dashboard" className="text-sm font-medium text-blue-600 hover:underline">
          ← Dashboard
        </Link>
      </div>

      {loadState === "loading" && <p className="text-sm text-gray-500">Loading project…</p>}
      {loadState === "error" && <p className="text-sm text-red-600">{loadError ?? "Failed to load project."}</p>}

      <section className="flex flex-col gap-3">
        <h2 className="text-sm font-semibold">Versions</h2>
        {sortedVersions.length === 0 ? (
          <p className="text-sm text-gray-500">No versions uploaded yet.</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {sortedVersions.map((version) => (
              <li key={version.id}>
                <Link
                  href={`/projects/${projectId}/versions/${version.id}`}
                  className="flex items-center justify-between rounded border border-gray-200 px-4 py-3 text-sm hover:border-gray-400"
                >
                  <span className="font-medium">Version {version.versionNo}</span>
                  <span className="text-xs text-gray-500">{new Date(version.uploadedAt).toLocaleString()}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="flex flex-col gap-3">
        <h2 className="text-sm font-semibold">Upload a new version</h2>
        <UploadZone
          projectId={projectId}
          onVersionRegistered={(version) => setVersions((prev) => [version, ...prev])}
        />
      </section>
    </main>
  );
}
