// Upload flow: presignUpload -> PUT -> registerVersion. The PUT to
// object storage is always simulated as a no-op resolved promise here --
// there is no real storage endpoint yet (spec §15, Phase 4/5), and the
// brief for this track is explicit that the PUT itself must not be a
// real network call. `presignUpload`/`registerVersion` go through
// `apiClient` (the only network boundary) when `useMock` is false, and
// fall back to small local fakes -- matching real wire shapes -- when it
// is true, the same pattern Track 2 uses for `mockReport`.
//
// The point of this component is the client-side state machine
// (idle -> presigning -> uploading -> registering -> done/error) with
// visible progress and failure states, even though every step is mocked.

"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { apiClient } from "@/lib/api-client";
import { useMock } from "@/lib/mock-data";
import type { PresignedUpload, Version } from "@/lib/types";

type UploadState =
  | { phase: "idle" }
  | { phase: "presigning"; fileName: string }
  | { phase: "uploading"; fileName: string; progress: number }
  | { phase: "registering"; fileName: string }
  | { phase: "done"; fileName: string; version: Version }
  | { phase: "error"; fileName: string; message: string };

function delay(ms: number) {
  return new Promise<void>((resolve) => setTimeout(resolve, ms));
}

// No-op simulated PUT to storage, animated so the progress UI is visible
// and testable without a real backend.
async function simulatedPut(onProgress: (pct: number) => void) {
  for (const pct of [20, 45, 70, 100]) {
    await delay(150);
    onProgress(pct);
  }
}

let mockUploadCounter = 0;

async function mockPresignUpload(projectId: string): Promise<PresignedUpload> {
  await delay(150);
  mockUploadCounter += 1;
  return {
    uploadUrl: `https://mock-storage.local/${projectId}/upload/${mockUploadCounter}`,
    storageKey: `mock/${projectId}/${Date.now()}-${mockUploadCounter}`,
  };
}

async function mockRegisterVersion(projectId: string): Promise<Version> {
  await delay(150);
  mockUploadCounter += 1;
  return {
    id: `version-mock-${mockUploadCounter}`,
    projectId,
    versionNo: mockUploadCounter,
    uploadedAt: new Date().toISOString(),
  };
}

// Not a real hash -- the frontend never computes content-derived values
// that matter to linting (spec §6.3); this is only a stand-in wire value
// for the mocked `registerVersion` call.
function fakeFileHash(file: File): string {
  return `mockhash-${file.name}-${file.size}-${file.lastModified}`;
}

export function UploadZone({
  projectId,
  onVersionRegistered,
}: {
  projectId: string | null;
  onVersionRegistered?: (version: Version) => void;
}) {
  const [state, setState] = useState<UploadState>({ phase: "idle" });
  const router = useRouter();

  const busy = state.phase === "presigning" || state.phase === "uploading" || state.phase === "registering";

  // Route to the processing page shortly after a version registers --
  // deferred to integration per the brief rather than done by this track
  // in isolation. The delay lets the "done" confirmation actually be
  // seen; the Link below still lets the user jump immediately.
  useEffect(() => {
    if (state.phase !== "done") return;
    const timer = setTimeout(() => {
      router.push(`/projects/${state.version.projectId}/versions/${state.version.id}`);
    }, 1200);
    return () => clearTimeout(timer);
  }, [state, router]);

  async function handleFile(file: File) {
    if (!projectId) {
      setState({ phase: "error", fileName: file.name, message: "Select a project before uploading." });
      return;
    }

    try {
      setState({ phase: "presigning", fileName: file.name });
      const presigned = useMock ? await mockPresignUpload(projectId) : await apiClient.presignUpload(projectId);

      setState({ phase: "uploading", fileName: file.name, progress: 0 });
      await simulatedPut((progress) =>
        setState((prev) => (prev.phase === "uploading" ? { ...prev, progress } : prev)),
      );

      setState({ phase: "registering", fileName: file.name });
      const version = useMock
        ? await mockRegisterVersion(projectId)
        : await apiClient.registerVersion(projectId, presigned.storageKey, fakeFileHash(file));

      setState({ phase: "done", fileName: file.name, version });
      onVersionRegistered?.(version);
    } catch (err) {
      setState({
        phase: "error",
        fileName: file.name,
        message: err instanceof Error ? err.message : "Upload failed",
      });
    }
  }

  return (
    <div className="flex flex-col gap-3">
      <label
        className={`flex flex-col items-center justify-center gap-2 rounded border border-dashed p-8 text-sm ${
          busy ? "cursor-wait border-gray-300 text-gray-400" : "cursor-pointer hover:border-gray-400"
        } ${state.phase === "error" ? "border-red-300 text-red-600" : "border-gray-300 text-gray-500"}`}
      >
        <span>
          {state.phase === "idle" && (projectId ? "Click to select a .docx manuscript" : "Select a project first")}
          {(state.phase === "presigning" || state.phase === "uploading" || state.phase === "registering") &&
            `Uploading ${state.fileName}…`}
          {state.phase === "done" && `${state.fileName} uploaded — select another file to upload again`}
          {state.phase === "error" && `${state.fileName}: ${state.message}`}
        </span>
        <input
          type="file"
          accept=".docx"
          className="hidden"
          disabled={busy || !projectId}
          onChange={(event) => {
            const file = event.target.files?.[0];
            event.target.value = "";
            if (!file) return;
            void handleFile(file);
          }}
        />
      </label>

      {state.phase === "presigning" && <p className="text-xs text-gray-500">Requesting upload URL…</p>}

      {state.phase === "uploading" && (
        <div className="flex flex-col gap-1">
          <div className="h-1.5 w-full overflow-hidden rounded-full bg-gray-100">
            <div
              className="h-full rounded-full bg-blue-500 transition-all"
              style={{ width: `${state.progress}%` }}
            />
          </div>
          <p className="text-xs text-gray-500">{state.progress}%</p>
        </div>
      )}

      {state.phase === "registering" && <p className="text-xs text-gray-500">Registering version…</p>}

      {state.phase === "done" && (
        <div className="rounded border border-green-200 bg-green-50 p-3 text-xs text-green-700">
          <p>
            Version {state.version.versionNo} registered for project {state.version.projectId}.
          </p>
          <Link
            href={`/projects/${state.version.projectId}/versions/${state.version.id}`}
            className="font-medium underline"
          >
            View processing status →
          </Link>
        </div>
      )}

      {state.phase === "error" && (
        <button
          type="button"
          onClick={() => setState({ phase: "idle" })}
          className="self-start text-xs font-medium text-blue-600 hover:underline"
        >
          Try again
        </button>
      )}
    </div>
  );
}
