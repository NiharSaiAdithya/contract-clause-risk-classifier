import type { ClauseData } from "../types";

export function SummaryBar({ clauses }: { clauses: ClauseData[] }) {
  const counts = { high: 0, medium: 0, low: 0 };
  for (const clause of clauses) {
    if (clause.risk_level) counts[clause.risk_level] += 1;
  }

  return (
    <div className="summary-bar">
      <span>{clauses.length} clauses</span>
      <span className="risk-badge risk-high">{counts.high} high risk</span>
      <span className="risk-badge risk-medium">{counts.medium} medium</span>
      <span className="risk-badge risk-low">{counts.low} low</span>
    </div>
  );
}
