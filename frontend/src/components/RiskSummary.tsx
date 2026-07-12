export function RiskSummary({ summary }: { summary: string | null }) {
  if (!summary) return null;

  return (
    <div className="risk-summary">
      <h2 className="risk-summary-heading">Overall risk summary</h2>
      <p className="risk-summary-text">{summary}</p>
    </div>
  );
}
