import { useState } from "react";
import type { ClauseData } from "../types";
import { ExplanationPanel } from "./ExplanationPanel";

const RISK_LABELS: Record<string, string> = {
  low: "LOW RISK",
  medium: "MEDIUM RISK",
  high: "HIGH RISK",
};

// Below this, the classifier itself isn't confident this text is really an instance of the
// predicted type -- often boilerplate (a title, a preamble sentence) that a heuristic clause
// splitter can't distinguish from an actual numbered/lettered clause. Flag it rather than show
// a confident-looking risk badge for what might not be a real clause at all.
const LOW_CONFIDENCE_THRESHOLD = 0.6;

export function ClauseCard({ clause }: { clause: ClauseData }) {
  const [expanded, setExpanded] = useState(false);

  const riskClass = clause.risk_level ? `risk-${clause.risk_level}` : "risk-none";
  const riskLabel = clause.risk_level ? RISK_LABELS[clause.risk_level] : "NOT SCORED";
  const typeLabel = clause.classification?.clause_type ?? "Unclassified";
  const confidenceValue = clause.classification?.confidence ?? null;
  const confidence = confidenceValue !== null ? `${Math.round(confidenceValue * 100)}%` : null;
  const isLowConfidence = confidenceValue !== null && confidenceValue < LOW_CONFIDENCE_THRESHOLD;

  return (
    <div className="clause-card">
      <button
        className="clause-card-header"
        onClick={() => setExpanded((e) => !e)}
        aria-expanded={expanded}
      >
        <span className="clause-type">{typeLabel}</span>
        {confidence && (
          <span className="clause-confidence">
            {confidence}
            {isLowConfidence && <span className="low-confidence-flag"> uncertain</span>}
          </span>
        )}
        <span className={`risk-badge ${riskClass}`}>{riskLabel}</span>
        <svg
          className={`expand-icon${expanded ? " is-expanded" : ""}`}
          width="14"
          height="14"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
          aria-hidden="true"
        >
          <path d="M6 9l6 6 6-6" />
        </svg>
      </button>
      {expanded &&
        (clause.shap && clause.shap.length > 0 ? (
          <>
            {isLowConfidence && (
              <p className="low-confidence-note">
                Low classification confidence -- this segment may be boilerplate (a title,
                heading, or preamble sentence) rather than a genuine "{typeLabel}" clause.
              </p>
            )}
            <ExplanationPanel
              tokens={clause.shap}
              riskRationale={clause.risk_rationale}
              riskRecommendation={clause.risk_recommendation}
            />
          </>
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
