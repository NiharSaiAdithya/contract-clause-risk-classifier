import type { CSSProperties } from "react";
import type { ShapToken } from "../types";

function tokenStyle(value: number, maxAbs: number): CSSProperties {
  if (maxAbs === 0) return {};
  const intensity = Math.min(Math.abs(value) / maxAbs, 1);
  const color = value >= 0 ? `rgba(220, 38, 38, ${intensity * 0.6})` : `rgba(37, 99, 235, ${intensity * 0.6})`;
  return { backgroundColor: color };
}

interface ExplanationPanelProps {
  tokens: ShapToken[];
  riskRationale?: string | null;
  riskRecommendation?: string | null;
}

export function ExplanationPanel({ tokens, riskRationale, riskRecommendation }: ExplanationPanelProps) {
  const maxAbs = Math.max(0, ...tokens.map((t) => Math.abs(t.shap_value)));

  return (
    <div className="explanation-panel">
      <p className="explanation-text">
        {tokens.map((t, i) => (
          <span key={i} className="shap-token" style={tokenStyle(t.shap_value, maxAbs)}>
            {t.token}
          </span>
        ))}
      </p>
      <p className="explanation-note">
        Red words pushed the model toward this classification, blue words pushed against it. Risk
        level is rule-derived from the clause text, not independently expert-verified.
      </p>
      {riskRationale && <p className="risk-reason">Why: {riskRationale}</p>}
      {riskRecommendation && <p className="risk-recommendation">Recommendation: {riskRecommendation}</p>}
    </div>
  );
}
