import type { SkippedRule } from "@/lib/report/types";

const REASON_LABELS: Record<string, string> = {
  llm_not_implemented: "LLM layer not implemented yet (Phase 7)",
  scope_not_found: "Rule's scope matched nothing in this document",
  check_not_implemented: "Check is registered but not implemented",
  no_references: "Document has no reference list to check against",
};

// Rules that didn't run are first-class, visible parts of every
// LintResult (CLAUDE.md core principle 3: "silence is never 'checked
// and clean'") -- this panel always renders when `skipped_rules` is
// non-empty, never hidden behind a toggle.
export function SkippedRulesPanel({ skippedRules }: { skippedRules: SkippedRule[] }) {
  if (skippedRules.length === 0) return null;

  return (
    <section className="border-t border-gray-200 px-4 py-3">
      <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-gray-500">
        Skipped rules ({skippedRules.length})
      </h2>
      <ul className="flex flex-col gap-1.5">
        {skippedRules.map((rule) => (
          <li
            key={rule.rule_id}
            className="flex items-center justify-between gap-2 rounded bg-gray-50 px-2.5 py-1.5 text-xs"
          >
            <span className="font-mono font-medium text-gray-700">{rule.rule_id}</span>
            <span className="text-right text-gray-500">
              {REASON_LABELS[rule.reason] ?? rule.reason}
            </span>
          </li>
        ))}
      </ul>
    </section>
  );
}
