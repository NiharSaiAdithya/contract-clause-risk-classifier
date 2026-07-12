import sys
from dataclasses import dataclass
from pathlib import Path

import shap

from .classifier import get_classifier_pipeline

ML_SCRIPTS_DIR = Path(__file__).resolve().parents[3] / "ml" / "scripts"
if str(ML_SCRIPTS_DIR) not in sys.path:
    sys.path.append(str(ML_SCRIPTS_DIR))

from risk_rules import reason_for_risk, score_risk_for_inference  # noqa: E402

# SHAP's default max_evals for a Partition explainer scales with clause token count (roughly
# 2x+, unbounded) -- a long clause can mean 500+ evaluations, each a full model forward pass.
# Measured on this project's Docker setup: unbounded ~180s/clause, capped at 64 ~22s/clause,
# a ~8x speedup for a real 519-token clause. Capping trades finer-grained attribution for a
# predictable upper bound on latency -- necessary since this endpoint is synchronous and any
# public-facing access (e.g. a demo tunnel) sits behind a hard proxy timeout.
_MAX_EVALS = 64

_explainer = None


def _get_explainer():
    global _explainer
    if _explainer is None:
        _explainer = shap.Explainer(get_classifier_pipeline())
    return _explainer


@dataclass
class TokenAttribution:
    token: str
    shap_value: float


@dataclass
class ClauseExplanation:
    clause_type: str
    confidence: float
    risk_level: str | None
    risk_reason: str | None
    tokens: list[TokenAttribution]


def explain_clause(text: str) -> ClauseExplanation:
    pipe = get_classifier_pipeline()
    predictions = pipe([text])[0]
    top = max(predictions, key=lambda p: p["score"])
    predicted_label = top["label"]
    confidence = top["score"]

    explainer = _get_explainer()
    shap_values = explainer([text], max_evals=_MAX_EVALS)
    class_index = list(shap_values.output_names).index(predicted_label)

    tokens = [
        TokenAttribution(token=str(token), shap_value=float(value))
        for token, value in zip(shap_values.data[0], shap_values.values[0][:, class_index])
        if str(token).strip()
    ]

    risk_level = score_risk_for_inference(predicted_label, text)
    risk_reason = reason_for_risk(predicted_label, text) if risk_level is not None else None

    return ClauseExplanation(
        clause_type=predicted_label,
        confidence=confidence,
        risk_level=risk_level,
        risk_reason=risk_reason,
        tokens=tokens,
    )
