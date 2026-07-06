"""Zero-shot LLM baseline: classifies the same val_df.csv clauses used to evaluate the fine-tuned
DistilBERT model (see run_model_eval.py), but with a general-purpose LLM given only the category
list -- no fine-tuning at all. Quantifies what fine-tuning actually bought for Weeks 16-17's paper
evaluation section.

Reuses the dotenv/Groq client pattern and rate-limit backoff from augment_data.py. Writes
incrementally (one row appended per completed call) so an interrupted run doesn't lose progress --
useful here since a full 1518-row run is expected to take a while and hit rate limits by design.

Run with --limit N to test on a small slice first (see verification step in the Weeks 16-17 plan)
before committing to the full run.
"""

import argparse
import csv
import os
import re
import sys
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from groq import Groq

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cuad_categories import CATEGORIES, OTHER_LABEL  # noqa: E402

ENV_PATH = Path(__file__).resolve().parents[2] / "backend" / ".env"
EVAL_DIR = Path(__file__).resolve().parents[1] / "data" / "eval"
VAL_DF_PATH = EVAL_DIR / "val_df.csv"
OUTPUT_PATH = EVAL_DIR / "zero_shot_predictions.csv"

ALL_LABELS = sorted(list(CATEGORIES.keys()) + [OTHER_LABEL])


def build_prompt(clause_text: str) -> str:
    label_list = "\n".join(f"- {label}" for label in ALL_LABELS)
    return (
        "You are classifying a single clause from a commercial contract into exactly one of the "
        f"following {len(ALL_LABELS)} categories:\n{label_list}\n\n"
        f'Clause:\n"""\n{clause_text}\n"""\n\n'
        'Respond with ONLY the category name, exactly as written above, and nothing else. If '
        f'none of the specific categories fit, respond with "{OTHER_LABEL}".'
    )


def parse_label(raw_text: str) -> str:
    cleaned = raw_text.strip().strip('"').strip(".")
    for label in ALL_LABELS:
        if cleaned.lower() == label.lower():
            return label
    # Fall back to substring match in case the model added extra words.
    for label in ALL_LABELS:
        if label.lower() in cleaned.lower():
            return label
    return OTHER_LABEL


def classify_one(client: Groq, clause_text: str) -> str:
    while True:
        try:
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": build_prompt(clause_text)}],
                temperature=0,
                max_completion_tokens=32,
            )
            return parse_label(response.choices[0].message.content or "")
        except Exception as exc:  # Groq API errors, transient -- retry with backoff.
            if "rate_limit_exceeded" in str(exc):
                print("  rate limited, waiting 35s before retrying")
                time.sleep(35)
            else:
                print(f"  call failed ({exc}), treating as Other")
                return OTHER_LABEL


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=None, help="Only classify the first N rows (for a quick test run).")
    args = parser.parse_args()

    load_dotenv(ENV_PATH)
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(f"GROQ_API_KEY not found after loading {ENV_PATH}")

    val_df = pd.read_csv(VAL_DF_PATH)
    if args.limit:
        val_df = val_df.head(args.limit)
    print(f"Classifying {len(val_df)} clauses with zero-shot llama-3.1-8b-instant")

    client = Groq(api_key=api_key)

    fieldnames = ["text", "clause_type", "predicted_label", "correct"]
    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for i, row in enumerate(val_df.itertuples(index=False), start=1):
            predicted = classify_one(client, row.text)
            writer.writerow(
                {
                    "text": row.text,
                    "clause_type": row.clause_type,
                    "predicted_label": predicted,
                    "correct": predicted == row.clause_type,
                }
            )
            f.flush()
            if i % 50 == 0 or i == len(val_df):
                print(f"  {i}/{len(val_df)} done")

    print(f"Saved zero-shot predictions to {OUTPUT_PATH}")

    result_df = pd.read_csv(OUTPUT_PATH)
    from sklearn.metrics import classification_report
    import json

    labels = sorted(set(result_df["clause_type"]) | set(result_df["predicted_label"]))
    report = classification_report(
        result_df["clause_type"], result_df["predicted_label"], labels=labels, output_dict=True, zero_division=0
    )
    report_path = EVAL_DIR / "zero_shot_report.json"
    report_path.write_text(json.dumps(report, indent=2))

    print(f"\nZero-shot macro F1: {report['macro avg']['f1-score']:.4f}")
    print(f"Zero-shot weighted F1: {report['weighted avg']['f1-score']:.4f}")
    print(f"Zero-shot accuracy: {report['accuracy']:.4f}")


if __name__ == "__main__":
    main()
