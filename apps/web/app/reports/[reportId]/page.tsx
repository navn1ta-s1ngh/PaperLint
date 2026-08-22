"use client";

// The core reading experience: issue list beside the document viewer,
// click-to-navigate via block_id (spec §7.4). Backed by apps/api's
// reports router, Phase 5 (spec §15).

import { useEffect, useState } from "react";

import { DocumentViewer } from "@/components/DocumentViewer";
import { IssueList } from "@/components/IssueList";
import { apiClient } from "@/lib/api-client";
import { mockReport, useMock } from "@/lib/mock-data";
import type { Report, Severity } from "@/lib/types";

type SeverityFilter = "all" | Severity;

const SEVERITY_FILTERS: { value: SeverityFilter; label: string }[] = [
  { value: "all", label: "All" },
  { value: "error", label: "Errors only" },
  { value: "warning", label: "Warnings only" },
];

export default function ReportPage({ params }: { params: { reportId: string } }) {
  // "not-started" / "in-progress" / "error" / "loaded" -- reports are
  // async by design, even though the mock path resolves immediately.
  const [status, setStatus] = useState<"loading" | "loaded" | "error">(
    useMock ? "loaded" : "loading",
  );
  const [report, setReport] = useState<Report | null>(useMock ? mockReport : null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [severityFilter, setSeverityFilter] = useState<SeverityFilter>("all");
  // Stored for a future track (Document Viewer) to consume; this page
  // only owns updating it via IssueItem's onNavigate callback.
  const [highlightedBlockId, setHighlightedBlockId] = useState<string | null>(null);

  useEffect(() => {
    if (useMock) {
      return;
    }

    let cancelled = false;
    setStatus("loading");
    setErrorMessage(null);

    apiClient
      .getReport(params.reportId)
      .then((fetched) => {
        if (cancelled) return;
        setReport(fetched);
        setStatus("loaded");
      })
      .catch((err: unknown) => {
        if (cancelled) return;
        setErrorMessage(err instanceof Error ? err.message : "Failed to load report");
        setStatus("error");
      });

    return () => {
      cancelled = true;
    };
  }, [params.reportId]);

  const issues = report?.issues ?? [];
  const filteredIssues = issues.filter(
    (issue) => severityFilter === "all" || issue.severity === severityFilter,
  );

  return (
    <main className="mx-auto grid max-w-6xl grid-cols-[minmax(0,1fr)_minmax(0,2fr)] gap-6 p-8">
      <div>
        <h1 className="mb-4 text-xl font-semibold">Report {params.reportId}</h1>

        <div className="mb-4 flex gap-2">
          {SEVERITY_FILTERS.map((option) => (
            <button
              key={option.value}
              type="button"
              onClick={() => setSeverityFilter(option.value)}
              className={`rounded px-3 py-1 text-xs font-medium ${
                severityFilter === option.value
                  ? "bg-gray-900 text-white"
                  : "bg-gray-100 text-gray-700 hover:bg-gray-200"
              }`}
            >
              {option.label}
            </button>
          ))}
        </div>

        {status === "loading" && <p className="text-sm text-gray-500">Loading report…</p>}
        {status === "error" && (
          <p className="text-sm text-red-600">
            Failed to load report{errorMessage ? `: ${errorMessage}` : "."}
          </p>
        )}
        {status === "loaded" && (
          <IssueList issues={filteredIssues} onNavigate={setHighlightedBlockId} />
        )}
      </div>
      <DocumentViewer highlightedBlockId={highlightedBlockId ?? undefined} />
    </main>
  );
}
