import { useState } from "react";
import type { ClauseData } from "../types";
import { ExplanationPanel } from "./ExplanationPanel";

const RISK_LABELS: Record<string, string> = {
  low: "LOW RISK",
  medium: "MEDIUM RISK",
  high: "HIGH RISK",
};

export function ClauseCard({ clause }: { clause: ClauseData }) {
  const [expanded, setExpanded] = useState(false);

  const riskClass = clause.risk_level ? `risk-${clause.risk_level}` : "risk-none";
  const riskLabel = clause.risk_level ? RISK_LABELS[clause.risk_level] : "NOT SCORED";
  const typeLabel = clause.classification?.clause_type ?? "Unclassified";
  const confidence = clause.classification
    ? `${Math.round(clause.classification.confidence * 100)}%`
    : null;

  return (
    <div className="clause-card">
      <button className="clause-card-header" onClick={() => setExpanded((e) => !e)}>
        <span className="clause-type">{typeLabel}</span>
        {confidence && <span className="clause-confidence">{confidence}</span>}
        <span className={`risk-badge ${riskClass}`}>{riskLabel}</span>
        <span className="expand-icon">{expanded ? "▲" : "▼"}</span>
      </button>
      {expanded &&
        (clause.shap && clause.shap.length > 0 ? (
          <ExplanationPanel
            tokens={clause.shap}
            riskRationale={clause.risk_rationale}
            riskRecommendation={clause.risk_recommendation}
          />
        ) : (
          <div className="explanation-panel">
            <p className="explanation-text">{clause.text}</p>
            {clause.risk_rationale && <p className="risk-reason">Why: {clause.risk_rationale}</p>}
            {clause.risk_recommendation && (
              <p className="risk-recommendation">Recommendation: {clause.risk_recommendation}</p>
            )}
          </div>
        ))}
    </div>
  );
}
