"use client";

// A single version: its processing status and, once complete, a link to
// its report. Backed by apps/api's reports router, Phase 5 (spec §15).
//
// Polls apiClient.getReport (or animates the mock report under
// NEXT_PUBLIC_USE_MOCK) until the job settles into "completed" or
// "failed", then redirects to /reports/[reportId] or shows a retry state.

import { useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";

import { ProcessingStatus } from "@/components/ProcessingStatus";
import { apiClient } from "@/lib/api-client";
import { mockReport, useMock } from "@/lib/mock-data";
import type { Report, ReportStatus } from "@/lib/types";

const POLL_INTERVAL_MS = 2000;
const MOCK_RUNNING_DELAY_MS = 1200;
const MOCK_SETTLE_DELAY_MS = 3200;

export default function VersionPage({
  params,
}: {
  params: { projectId: string; versionId: string };
}) {
  const { projectId, versionId } = params;
  const router = useRouter();

  const [report, setReport] = useState<Report | null>(null);
  const [status, setStatus] = useState<ReportStatus>("pending");
  const [error, setError] = useState<string | null>(null);
  // Bumping this re-runs the polling/animation effect, i.e. "retry".
  const [attempt, setAttempt] = useState(0);
  const redirectedRef = useRef(false);

  useEffect(() => {
    let cancelled = false;
    redirectedRef.current = false;
    setStatus("pending");
    setError(null);
    setReport(null);

    if (useMock) {
      // No real backend yet -- animate pending -> running ->
      // completed/failed on a timer against the mock report so the
      // polling UI is actually visible/testable. A versionId containing
      // "fail" (e.g. "version-fail") deliberately animates to the failed
      // state, so the retry UI is exercisable without a backend too.
      const shouldFail = versionId.toLowerCase().includes("fail");

      const runningTimer = setTimeout(() => {
        if (cancelled) return;
        setStatus("running");
      }, MOCK_RUNNING_DELAY_MS);

      const settleTimer = setTimeout(() => {
        if (cancelled) return;
        if (shouldFail) {
          setStatus("failed");
          setError("The linting engine crashed while processing this version.");
          return;
        }
        const finished: Report = { ...mockReport, versionId, status: "completed" };
        setReport(finished);
        setStatus("completed");
      }, MOCK_SETTLE_DELAY_MS);

      return () => {
        cancelled = true;
        clearTimeout(runningTimer);
        clearTimeout(settleTimer);
      };
    }

    // Live mode: poll apiClient.getReport until the job settles.
    //
    // TODO(backend): the frozen api-client contract only exposes
    // GET /reports/{report_id} -- there is no version -> report lookup
    // endpoint yet. Until one exists, versionId is used as a stand-in
    // reportId so this page can still poll; replace with a real lookup
    // once the API adds a way to resolve a version's report id.
    let intervalId: ReturnType<typeof setInterval> | undefined;

    async function poll() {
      try {
        const fetched = await apiClient.getReport(versionId);
        if (cancelled) return;
        setReport(fetched);
        setStatus(fetched.status);
        setError(null);
        if (fetched.status === "completed" || fetched.status === "failed") {
          if (intervalId) clearInterval(intervalId);
        }
      } catch (err) {
        if (cancelled) return;
        setStatus("failed");
        setError(err instanceof Error ? err.message : "Failed to fetch report status.");
        if (intervalId) clearInterval(intervalId);
      }
    }

    poll();
    intervalId = setInterval(poll, POLL_INTERVAL_MS);

    return () => {
      cancelled = true;
      if (intervalId) clearInterval(intervalId);
    };
  }, [versionId, attempt]);

  useEffect(() => {
    if (status === "completed" && report && !redirectedRef.current) {
      redirectedRef.current = true;
      router.push(`/reports/${report.id}`);
    }
  }, [status, report, router]);

  function handleRetry() {
    setAttempt((n) => n + 1);
  }

  return (
    <main className="mx-auto flex max-w-3xl flex-col gap-4 p-8">
      <h1 className="text-xl font-semibold">
        Version {versionId} — Project {projectId}
      </h1>

      <ProcessingStatus status={status} errorMessage={error} onRetry={handleRetry} />

      {status === "pending" && (
        <p className="text-sm text-gray-500">Waiting for the job to start…</p>
      )}
      {status === "running" && (
        <p className="text-sm text-gray-500">
          Running the linting engine against this version…
        </p>
      )}
      {status === "completed" && (
        <p className="text-sm text-gray-500">Report ready — redirecting…</p>
      )}
    </main>
  );
}
