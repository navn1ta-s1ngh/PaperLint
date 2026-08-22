import type { Severity } from "@/lib/report/types";

// Error/warning must be distinguishable without relying on colour alone
// (Phase 2.5 task §5): each tag pairs a shape (not just a colour swatch)
// with a always-visible text label, so it still reads correctly for a
// colour-blind viewer or in greyscale/print.
const STYLES: Record<Severity, { classes: string; icon: string; label: string }> = {
  error: {
    classes: "bg-red-50 text-red-800 border-red-300",
    icon: "✕", // ✕ multiplication x
    label: "Error",
  },
  warning: {
    classes: "bg-amber-50 text-amber-900 border-amber-300",
    icon: "▲", // ▲ triangle
    label: "Warning",
  },
};

export function SeverityTag({ severity }: { severity: Severity }) {
  const { classes, icon, label } = STYLES[severity];
  return (
    <span
      className={`inline-flex items-center gap-1 rounded border px-1.5 py-0.5 text-xs font-semibold ${classes}`}
    >
      <span aria-hidden="true">{icon}</span>
      {label}
    </span>
  );
}
