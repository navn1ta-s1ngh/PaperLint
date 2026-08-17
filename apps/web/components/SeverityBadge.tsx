import type { Severity } from "@/lib/types";

const STYLES: Record<Severity, string> = {
  error: "bg-red-100 text-red-800",
  warning: "bg-amber-100 text-amber-800",
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span className={`rounded px-2 py-0.5 text-xs font-medium ${STYLES[severity]}`}>
      {severity}
    </span>
  );
}
