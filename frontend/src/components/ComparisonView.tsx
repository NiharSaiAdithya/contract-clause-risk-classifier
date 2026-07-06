import type { CompareResponse } from "../types";

const STATUS_LABELS: Record<string, string> = {
  both: "In both",
  only_in_a: "Only in A",
  only_in_b: "Only in B",
};

function riskCell(risk: string | null) {
  if (!risk) return <span className="risk-badge risk-none">—</span>;
  return <span className={`risk-badge risk-${risk}`}>{risk.toUpperCase()}</span>;
}

export function ComparisonView({ result }: { result: CompareResponse }) {
  return (
    <div className="comparison-view">
      <h2>
        {result.document_a.filename} vs {result.document_b.filename}
      </h2>
      <table className="comparison-table">
        <thead>
          <tr>
            <th>Clause Type</th>
            <th>Doc A Risk</th>
            <th>Doc B Risk</th>
            <th>Status</th>
          </tr>
        </thead>
        <tbody>
          {result.comparison.map((row) => (
            <tr key={row.clause_type} className={row.risk_changed ? "risk-changed-row" : ""}>
              <td>{row.clause_type}</td>
              <td>{riskCell(row.risk_a)}</td>
              <td>{riskCell(row.risk_b)}</td>
              <td>{STATUS_LABELS[row.status]}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
