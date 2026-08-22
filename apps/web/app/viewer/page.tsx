import Link from "next/link";
import { loadReport, loadDocumentHtml, type SampleVariant } from "@/lib/report/data-source";
import { ReportViewer } from "@/components/viewer/ReportViewer";

// Standalone report viewer (Phase 2.5): reads static fixture files via
// the `loadReport`/`loadDocumentHtml` seam (lib/report/data-source.ts)
// -- no API call, no auth, no upload. `?sample=valid` swaps in the
// zero-issue fixture so the empty state has real data behind it, per
// the task brief.
export default async function ViewerPage({
  searchParams,
}: {
  searchParams: { sample?: string };
}) {
  const variant: SampleVariant = searchParams?.sample === "valid" ? "valid" : "invalid";
  const [report, documentHtml] = await Promise.all([
    loadReport(variant),
    loadDocumentHtml(variant),
  ]);

  return (
    <main className="flex h-screen flex-col">
      <div className="flex items-center gap-3 border-b border-gray-200 bg-gray-50 px-6 py-1.5 text-xs">
        <span className="text-gray-500">Sample:</span>
        <Link
          href="/viewer?sample=invalid"
          className={variant === "invalid" ? "font-semibold text-gray-900" : "text-blue-600 hover:underline"}
        >
          ieee-invalid.docx
        </Link>
        <Link
          href="/viewer?sample=valid"
          className={variant === "valid" ? "font-semibold text-gray-900" : "text-blue-600 hover:underline"}
        >
          ieee-valid.docx (empty state)
        </Link>
      </div>
      <div className="min-h-0 flex-1">
        <ReportViewer report={report} documentHtml={documentHtml} />
      </div>
    </main>
  );
}
