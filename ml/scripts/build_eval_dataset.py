"""Reproduces the notebook's data-prep + train/val split locally, deterministically, so Weeks
16-17 evaluation can run against a real held-out set without another Colab round-trip.

This mirrors `ml/notebooks/finetune_clause_classifier.ipynb`'s data-prep cells exactly (same
rarest-first dedup order, same "Other" capping, same `random_state=42` stratified 80/20 split) --
see build_notebook.py's generation script for the original inlined version. It's written as a
plain script (not inlined like the notebook) because this never needs to run in Colab: it only
reads local files (ml/data/master_clauses.csv) and imports from ml/scripts/ directly.

Output: ml/data/eval/val_df.csv -- the single held-out set reused by run_model_eval.py,
zero_shot_baseline.py, and build_human_eval_sample.py, so all three draw from the identical rows.
"""

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cuad_categories import CATEGORIES, OTHER_LABEL, SPARSE_OTHER_SOURCE_CATEGORIES, resolve_column  # noqa: E402
from risk_rules import (  # noqa: E402
    score_auto_renewal,
    score_generic_presence,
    score_governing_law,
    score_limitation_of_liability,
    score_termination,
)

MASTER_CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "master_clauses.csv"
OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "eval"
RANDOM_SEED = 42


def parse_spans(cell_value) -> list[str]:
    if pd.isna(cell_value) or not str(cell_value).strip():
        return []
    try:
        import ast

        parsed = ast.literal_eval(cell_value)
        if isinstance(parsed, list):
            return [str(s).strip() for s in parsed if str(s).strip()]
    except (ValueError, SyntaxError):
        pass
    return [str(cell_value).strip()] if str(cell_value).strip() else []


def score_clause(label: str, cfg_columns: dict, span: str, row: pd.Series) -> str:
    risk_fn = CATEGORIES[label]["risk_fn"]
    if risk_fn == "termination":
        return score_termination(span, row.get(cfg_columns["answer_column"], ""))
    if risk_fn == "auto_renewal":
        notice_spans = parse_spans(row.get(cfg_columns["notice_text_column"]))
        notice_text = notice_spans[0] if notice_spans else ""
        return score_auto_renewal(span, row.get(cfg_columns["answer_column"], ""), notice_text)
    if risk_fn == "governing_law":
        return score_governing_law(span)
    if risk_fn == "limitation_of_liability":
        return score_limitation_of_liability(
            span,
            row.get(cfg_columns["answer_column"], ""),
            row.get(cfg_columns["uncapped_answer_column"], ""),
        )
    return score_generic_presence()


def main():
    df = pd.read_csv(MASTER_CSV_PATH)
    print(f"{len(df)} contracts, {len(df.columns)} columns")

    resolved = {
        label: {k: resolve_column(df.columns, v) for k, v in cfg["columns"].items()}
        for label, cfg in CATEGORIES.items()
    }
    print(f"{len(resolved)} real categories resolved.")

    # Rarest-first processing order so drop_duplicates hands multi-labeled shared spans to the
    # scarcer category first (see project_milestone_progress.md's "class-imbalance bug" writeup).
    category_counts = {
        label: sum(len(parse_spans(v)) for v in df[resolved[label]["text_column"]])
        for label in CATEGORIES
    }
    category_order = sorted(CATEGORIES, key=lambda label: category_counts[label])
    print("Category processing order (rarest first):", category_order)

    records = []
    for label in category_order:
        cols = resolved[label]
        text_col = cols["text_column"]
        for _, row in df.iterrows():
            for span in parse_spans(row.get(text_col)):
                records.append(
                    {"text": span, "clause_type": label, "risk_level": score_clause(label, cols, span, row)}
                )

    positive_df = pd.DataFrame(records).drop_duplicates(subset="text").reset_index(drop=True)
    print(f"Positive examples: {len(positive_df)}")
    print(positive_df["clause_type"].value_counts())

    other_records = []
    for cat in SPARSE_OTHER_SOURCE_CATEGORIES:
        try:
            col = resolve_column(df.columns, cat)
        except KeyError:
            continue
        for _, row in df.iterrows():
            for span in parse_spans(row.get(col)):
                other_records.append({"text": span, "clause_type": OTHER_LABEL, "risk_level": None})

    other_df = pd.DataFrame(other_records).drop_duplicates(subset="text").reset_index(drop=True)
    print(f"Other (negative) examples before capping: {len(other_df)}")

    avg_class_size = int(positive_df.groupby("clause_type").size().mean())
    other_df = other_df.sample(n=min(avg_class_size, len(other_df)), random_state=RANDOM_SEED).reset_index(drop=True)
    print(f"Other examples after capping to ~avg class size ({avg_class_size}): {len(other_df)}")

    all_df = pd.concat([positive_df, other_df], ignore_index=True)
    all_df = all_df.sample(frac=1, random_state=RANDOM_SEED).reset_index(drop=True)
    print(all_df["clause_type"].value_counts())

    from sklearn.model_selection import train_test_split

    labels = sorted(all_df["clause_type"].unique())
    label2id = {label: i for i, label in enumerate(labels)}
    all_df["label_id"] = all_df["clause_type"].map(label2id)

    try:
        train_df, val_df = train_test_split(
            all_df, test_size=0.2, random_state=RANDOM_SEED, stratify=all_df["label_id"]
        )
    except ValueError:
        train_df, val_df = train_test_split(all_df, test_size=0.2, random_state=RANDOM_SEED)

    print(f"Train: {len(train_df)}, Val: {len(val_df)}, Classes: {len(labels)}")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    val_path = OUTPUT_DIR / "val_df.csv"
    val_df[["text", "clause_type", "risk_level", "label_id"]].reset_index(drop=True).to_csv(val_path, index=False)
    print(f"Saved {len(val_df)}-row val_df to {val_path}")
    print(val_df["clause_type"].value_counts())


if __name__ == "__main__":
    main()
