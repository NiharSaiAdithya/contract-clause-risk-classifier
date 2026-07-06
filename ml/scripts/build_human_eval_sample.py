"""Builds the rating sheet for the Weeks 16-17 SHAP explainability human-eval study.

Samples a stratified set of clauses from val_predictions.csv (same held-out set used for the
classification metrics and the zero-shot baseline -- see build_eval_dataset.py /
run_model_eval.py), generates a real SHAP explanation for each using the same
shap.Explainer-over-pipeline approach as backend/app/services/explain.py, and writes a CSV a
rater can fill in directly.

Sampling strategy: a mix of correct-high-confidence, correct-low-confidence, and incorrect
predictions, spread across as many distinct clause types as the budget allows (including the
License Grant/Exclusivity/Competitive Restriction Exception/Non-Compete confusion cluster, since
that's the most interesting case for judging whether explanations stay plausible even when the
label is wrong). Classification metrics alone don't validate the explainability half of the
project's contribution -- this is what does.
"""

import sys
from pathlib import Path

import pandas as pd
import shap

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))

from app.services.classifier import get_classifier_pipeline  # noqa: E402

EVAL_DIR = Path(__file__).resolve().parents[1] / "data" / "eval"
PREDICTIONS_PATH = EVAL_DIR / "val_predictions.csv"
OUTPUT_PATH = EVAL_DIR / "human_eval_template.csv"
INSTRUCTIONS_PATH = EVAL_DIR / "HUMAN_EVAL_INSTRUCTIONS.txt"

RANDOM_SEED = 7
TOP_N_TOKENS = 5

BUCKET_TARGETS = {
    "correct_high": 10,  # correct, confidence >= 0.85
    "correct_low": 8,  # correct, confidence < 0.85
    "incorrect": 8,  # wrong prediction -- do the highlighted tokens still look plausible?
}


def stratified_sample(df: pd.DataFrame) -> pd.DataFrame:
    correct = df[df["correct"]]
    incorrect = df[~df["correct"]]

    buckets = {
        "correct_high": correct[correct["confidence"] >= 0.85],
        "correct_low": correct[correct["confidence"] < 0.85],
        "incorrect": incorrect,
    }

    picked = []
    used_categories: set[str] = set()
    for name, target in BUCKET_TARGETS.items():
        pool = buckets[name].sample(frac=1, random_state=RANDOM_SEED)
        # Prefer rows whose clause_type hasn't already been picked, for category diversity.
        diverse = pool[~pool["clause_type"].isin(used_categories)]
        rest = pool[pool["clause_type"].isin(used_categories)]
        chosen = pd.concat([diverse, rest]).head(target)
        used_categories.update(chosen["clause_type"])
        picked.append(chosen)

    return pd.concat(picked, ignore_index=True)


def top_tokens_string(tokens: list[str], values: list[float]) -> str:
    pairs = [(t, v) for t, v in zip(tokens, values) if str(t).strip()]
    pairs.sort(key=lambda p: abs(p[1]), reverse=True)
    parts = [f"{t.strip()}({v:+.2f})" for t, v in pairs[:TOP_N_TOKENS]]
    return ", ".join(parts)


def main():
    val_df = pd.read_csv(PREDICTIONS_PATH)
    sample_df = stratified_sample(val_df)
    print(f"Sampled {len(sample_df)} clauses across {sample_df['clause_type'].nunique()} categories")
    print(sample_df["clause_type"].value_counts())

    pipe = get_classifier_pipeline()
    explainer = shap.Explainer(pipe)

    rows = []
    for i, row in enumerate(sample_df.itertuples(index=False), start=1):
        shap_values = explainer([row.text])
        class_index = list(shap_values.output_names).index(row.predicted_label)
        top_tokens = top_tokens_string(
            list(shap_values.data[0]), list(shap_values.values[0][:, class_index])
        )
        rows.append(
            {
                "id": i,
                "text": row.text,
                "true_label": row.clause_type,
                "predicted_label": row.predicted_label,
                "confidence": round(row.confidence, 4),
                "correct": row.correct,
                "top_contributing_tokens": top_tokens,
                "plausibility_1_5": "",
                "notes": "",
            }
        )
        print(f"  {i}/{len(sample_df)} explained")

    out_df = pd.DataFrame(rows)
    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    out_df.to_csv(OUTPUT_PATH, index=False)
    print(f"Saved human-eval template to {OUTPUT_PATH}")

    INSTRUCTIONS_PATH.write_text(
        "Human-eval rating instructions\n"
        "===============================\n\n"
        f"1. Copy {OUTPUT_PATH.name} to human_eval_rater_<your_name>.csv (e.g. "
        "human_eval_rater_adithya.csv) in this same folder -- one copy per rater.\n"
        "2. For each row, read the clause text, the predicted clause type, and the "
        "top_contributing_tokens column (the words SHAP found most responsible for that "
        "prediction, with their signed contribution -- positive pushes toward the predicted "
        "label, negative pushes away).\n"
        "3. Fill in plausibility_1_5: how plausible is it that these highlighted words explain "
        "the prediction, on a scale of 1 (nonsensical) to 5 (exactly the words a person would "
        "point to)? Rate this even when `correct` is False -- a wrong prediction can still have "
        "a plausible-looking explanation, which is itself worth recording.\n"
        "4. Optionally add free-text notes for anything that stood out.\n"
        "5. Run `python ml/scripts/analyze_human_eval.py` once at least one rater file is filled "
        "in -- it reports descriptive stats always, and adds inter-rater agreement automatically "
        "once 2+ rater files exist.\n"
    )
    print(f"Saved rating instructions to {INSTRUCTIONS_PATH}")


if __name__ == "__main__":
    main()
