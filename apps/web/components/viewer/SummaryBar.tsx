import type { LintReport } from "@/lib/report/types";

export function SummaryBar({ report }: { report: LintReport }) {
  const { summary } = report;
  return (
    <div className="flex flex-wrap items-center justify-between gap-4 border-b border-gray-200 bg-white px-6 py-4">
      <div>
        <h1 className="text-base font-semibold text-gray-900">{report.template_name}</h1>
        <p className="text-xs text-gray-500">
          {report.document.filename} &middot; engine {report.engine_version} &middot; spec{" "}
          {report.spec_version}
          {report.status === "completed_with_errors" && (
            <span className="ml-2 font-medium text-red-700">
              completed with errors
            </span>
          )}
        </p>
      </div>
      <dl className="flex items-center gap-4 text-sm">
        <div className="flex items-center gap-1.5">
          <span aria-hidden="true" className="text-red-700">
            ✕
          </span>
          <dt className="sr-only">Errors</dt>
          <dd className="font-semibold text-red-800">{summary.errors}</dd>
          <span className="text-gray-500">errors</span>
        </div>
        <div className="flex items-center gap-1.5">
          <span aria-hidden="true" className="text-amber-700">
            ▲
          </span>
          <dt className="sr-only">Warnings</dt>
          <dd className="font-semibold text-amber-900">{summary.warnings}</dd>
          <span className="text-gray-500">warnings</span>
        </div>
        <div className="flex items-center gap-1.5 text-gray-500">
          <dt className="sr-only">Skipped rules</dt>
          <dd className="font-medium text-gray-700">{summary.skipped}</dd>
          <span>skipped</span>
        </div>
        {summary.rule_errors > 0 && (
          <div className="flex items-center gap-1.5 text-red-700">
            <dt className="sr-only">Rule errors</dt>
            <dd className="font-medium">{summary.rule_errors}</dd>
            <span>rule errors</span>
          </div>
        )}
      </dl>
    </div>
  );
}
