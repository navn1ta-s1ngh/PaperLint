import type { ReportStatus } from "@/lib/types";

const LABELS: Record<ReportStatus, string> = {
  pending: "Queued",
  running: "Analyzing…",
  completed: "Complete",
  failed: "Failed",
};

export function ProcessingStatus({
  status,
  errorMessage,
  onRetry,
}: {
  status: ReportStatus;
  /** Only rendered when status === "failed". */
  errorMessage?: string | null;
  /** Only rendered when status === "failed" and a retry handler is given. */
  onRetry?: () => void;
}) {
  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center gap-2 text-sm text-gray-700">
        <span
          className={`h-2 w-2 rounded-full ${
            status === "completed"
              ? "bg-green-500"
              : status === "failed"
                ? "bg-red-500"
                : "bg-amber-500 animate-pulse"
          }`}
        />
        {LABELS[status]}
      </div>

      {status === "failed" && (
        <div className="flex items-center justify-between gap-3 rounded-md border border-red-200 bg-red-50 p-3 text-sm text-red-700">
          <span>{errorMessage ?? "Processing failed. Please try again."}</span>
          {onRetry && (
            <button
              type="button"
              onClick={onRetry}
              className="shrink-0 rounded bg-red-600 px-3 py-1 text-xs font-medium text-white hover:bg-red-700"
            >
              Retry
            </button>
          )}
        </div>
      )}
    </div>
  );
}
