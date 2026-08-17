import type { ReportStatus } from "@/lib/types";

const LABELS: Record<ReportStatus, string> = {
  pending: "Queued",
  running: "Analyzing…",
  completed: "Complete",
  failed: "Failed",
};

export function ProcessingStatus({ status }: { status: ReportStatus }) {
  return (
    <div className="flex items-center gap-2 text-sm text-gray-700">
      <span
        className={`h-2 w-2 rounded-full ${
          status === "completed"
            ? "bg-green-500"
            : status === "failed"
              ? "bg-red-500"
              : "bg-amber-500"
        }`}
      />
      {LABELS[status]}
    </div>
  );
}
