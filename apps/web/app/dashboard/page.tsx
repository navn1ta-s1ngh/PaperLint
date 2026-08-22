// Project list + "new project" form + upload entry point. Renders from
// `mockProjects` under the mock flag (spec §6.3 -- the frontend never
// computes or interprets a rule itself; here it just lists/creates
// projects and hands files to UploadZone's mocked upload flow), and
// falls back to `apiClient` when `NEXT_PUBLIC_USE_MOCK=false`.

"use client";

import { useEffect, useState, type FormEvent } from "react";
import Link from "next/link";
import { apiClient } from "@/lib/api-client";
import { mockProjects, useMock } from "@/lib/mock-data";
import { UploadZone } from "@/components/UploadZone";
import type { Project, Version } from "@/lib/types";

const TEMPLATES = [
  { id: "ieee", label: "IEEE Conference" },
  { id: "elsevier", label: "Elsevier" },
];

type LoadState = "loading" | "ready" | "error";

let localProjectCounter = 0;

export default function DashboardPage() {
  const [projects, setProjects] = useState<Project[]>(useMock ? mockProjects : []);
  const [loadState, setLoadState] = useState<LoadState>(useMock ? "ready" : "loading");
  const [loadError, setLoadError] = useState<string | null>(null);

  const [title, setTitle] = useState("");
  const [templateId, setTemplateId] = useState(TEMPLATES[0].id);
  const [createError, setCreateError] = useState<string | null>(null);

  const [selectedProjectId, setSelectedProjectId] = useState<string | null>(
    useMock ? mockProjects[0]?.id ?? null : null,
  );
  const [recentVersions, setRecentVersions] = useState<Version[]>([]);

  // Not-started / in-progress / error, per the brief's three-state rule --
  // applied here to the project list fetch, not just report polling.
  useEffect(() => {
    if (useMock) return;
    let cancelled = false;
    setLoadState("loading");
    apiClient
      .listProjects()
      .then((fetched) => {
        if (cancelled) return;
        setProjects(fetched);
        setSelectedProjectId((current) => current ?? fetched[0]?.id ?? null);
        setLoadState("ready");
      })
      .catch((err) => {
        if (cancelled) return;
        setLoadError(err instanceof Error ? err.message : "Failed to load projects");
        setLoadState("error");
      });
    return () => {
      cancelled = true;
    };
  }, []);

  async function handleCreateProject(event: FormEvent) {
    event.preventDefault();
    setCreateError(null);
    const trimmed = title.trim();
    if (!trimmed) {
      setCreateError("Title is required.");
      return;
    }

    try {
      let project: Project;
      if (useMock) {
        localProjectCounter += 1;
        project = {
          id: `project-local-${localProjectCounter}`,
          title: trimmed,
          templateId,
          createdAt: new Date().toISOString(),
        };
      } else {
        project = await apiClient.createProject(trimmed, templateId);
      }
      setProjects((prev) => [project, ...prev]);
      setSelectedProjectId(project.id);
      setTitle("");
    } catch (err) {
      setCreateError(err instanceof Error ? err.message : "Failed to create project");
    }
  }

  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-8 p-8">
      <div>
        <h1 className="text-xl font-semibold">Dashboard</h1>
        <p className="text-sm text-gray-500">Your projects and manuscript uploads.</p>
      </div>

      <section className="flex flex-col gap-3 rounded border border-gray-200 p-4">
        <h2 className="text-sm font-semibold">New project</h2>
        <form onSubmit={handleCreateProject} className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex flex-1 flex-col gap-1">
            <label htmlFor="project-title" className="text-xs text-gray-600">
              Title
            </label>
            <input
              id="project-title"
              type="text"
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="e.g. Attention Mechanisms in Sparse Transformers"
              className="rounded border border-gray-300 px-3 py-2 text-sm"
            />
          </div>
          <div className="flex flex-col gap-1">
            <label htmlFor="project-template" className="text-xs text-gray-600">
              Template
            </label>
            <select
              id="project-template"
              value={templateId}
              onChange={(event) => setTemplateId(event.target.value)}
              className="rounded border border-gray-300 px-3 py-2 text-sm"
            >
              {TEMPLATES.map((template) => (
                <option key={template.id} value={template.id}>
                  {template.label}
                </option>
              ))}
            </select>
          </div>
          <button
            type="submit"
            className="rounded bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
          >
            Create project
          </button>
        </form>
        {createError && <p className="text-xs text-red-600">{createError}</p>}
      </section>

      <section className="flex flex-col gap-3">
        <h2 className="text-sm font-semibold">Projects</h2>
        {loadState === "loading" && <p className="text-sm text-gray-500">Loading projects…</p>}
        {loadState === "error" && <p className="text-sm text-red-600">{loadError ?? "Failed to load projects."}</p>}
        {loadState === "ready" && projects.length === 0 && (
          <p className="text-sm text-gray-500">No projects yet — create one above.</p>
        )}
        {loadState === "ready" && projects.length > 0 && (
          <ul className="flex flex-col gap-2">
            {projects.map((project) => (
              <li key={project.id}>
                <Link
                  href={`/projects/${project.id}`}
                  className="flex items-center justify-between rounded border border-gray-200 px-4 py-3 text-sm hover:border-gray-400"
                >
                  <span className="font-medium">{project.title}</span>
                  <span className="text-xs uppercase text-gray-500">{project.templateId}</span>
                </Link>
              </li>
            ))}
          </ul>
        )}
      </section>

      <section className="flex flex-col gap-3">
        <h2 className="text-sm font-semibold">Upload a manuscript version</h2>
        <div className="flex flex-col gap-1">
          <label htmlFor="upload-project" className="text-xs text-gray-600">
            Project
          </label>
          <select
            id="upload-project"
            value={selectedProjectId ?? ""}
            onChange={(event) => setSelectedProjectId(event.target.value || null)}
            className="w-full rounded border border-gray-300 px-3 py-2 text-sm sm:w-72"
          >
            <option value="" disabled>
              Select a project
            </option>
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.title}
              </option>
            ))}
          </select>
        </div>
        <UploadZone
          projectId={selectedProjectId}
          onVersionRegistered={(version) => setRecentVersions((prev) => [version, ...prev])}
        />
        {recentVersions.length > 0 && (
          <p className="text-xs text-gray-500">
            {recentVersions.length} version{recentVersions.length > 1 ? "s" : ""} uploaded this session.
          </p>
        )}
      </section>
    </main>
  );
}
