import type { RuleError } from "@/lib/report/types";

// Distinct from SkippedRulesPanel: a skip is expected and explained by
// the pipeline; a rule error is a bug in a check (CLAUDE.md: "a broken
// check must degrade the report... never crash the whole run"). Shown
// only when non-empty -- both committed sample fixtures have an empty
// `rule_errors` array (0 broken checks in either run), so this panel
// never renders against real sample data today; that's expected, not a
// bug, and is not something to fake data to exercise.
export function RuleErrorsPanel({ ruleErrors }: { ruleErrors: RuleError[] }) {
  if (ruleErrors.length === 0) return null;

  return (
    <section className="border-t border-red-200 bg-red-50 px-4 py-3">
      <h2 className="mb-2 text-xs font-semibold uppercase tracking-wide text-red-700">
        Rule errors ({ruleErrors.length})
      </h2>
      <ul className="flex flex-col gap-1.5">
        {ruleErrors.map((err) => (
          <li key={err.rule_id} className="rounded bg-white px-2.5 py-1.5 text-xs">
            <span className="font-mono font-medium text-red-800">{err.rule_id}</span>
            <p className="mt-0.5 text-red-700">{err.error}</p>
          </li>
        ))}
      </ul>
    </section>
  );
}
