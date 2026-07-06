"""Reads back filled-in human-eval rating sheets (ml/data/eval/human_eval_rater_*.csv, produced by
duplicating build_human_eval_sample.py's template per HUMAN_EVAL_INSTRUCTIONS.txt) and reports:

- Descriptive stats (always): mean/median plausibility overall, by clause_type, and by whether the
  underlying prediction was correct or incorrect -- works with just one rater.
- Inter-rater agreement (only if 2+ rater files are present): Fleiss' kappa across all raters if
  there are 3+, or Cohen's kappa for exactly 2 -- both computed on the plausibility scores
  discretized to their 1-5 integer values.

Designed to work whether the human-eval study ends up solo-rated or multi-rated (undecided at
Weeks 16-17 planning time) -- see docs/evaluation.md for how this feeds into the paper.
"""

import glob
from pathlib import Path

import pandas as pd

EVAL_DIR = Path(__file__).resolve().parents[1] / "data" / "eval"


def load_rater_files() -> dict[str, pd.DataFrame]:
    paths = sorted(glob.glob(str(EVAL_DIR / "human_eval_rater_*.csv")))
    raters = {}
    for path in paths:
        name = Path(path).stem.replace("human_eval_rater_", "")
        df = pd.read_csv(path)
        if df["plausibility_1_5"].isna().any() or (df["plausibility_1_5"] == "").any():
            print(f"WARNING: {path} has unfilled plausibility_1_5 rows -- skipping incomplete rows for stats.")
        raters[name] = df
    return raters


def descriptive_stats(name: str, df: pd.DataFrame):
    rated = df[pd.to_numeric(df["plausibility_1_5"], errors="coerce").notna()].copy()
    rated["plausibility_1_5"] = pd.to_numeric(rated["plausibility_1_5"])
    if rated.empty:
        print(f"[{name}] no filled-in ratings yet.")
        return

    print(f"\n=== Rater: {name} ({len(rated)}/{len(df)} rows rated) ===")
    print(f"Mean plausibility: {rated['plausibility_1_5'].mean():.2f}")
    print(f"Median plausibility: {rated['plausibility_1_5'].median():.1f}")

    print("\nBy prediction correctness:")
    print(rated.groupby("correct")["plausibility_1_5"].agg(["mean", "count"]))

    print("\nBy clause type:")
    print(rated.groupby("true_label")["plausibility_1_5"].agg(["mean", "count"]).sort_values("mean"))


def agreement_stats(raters: dict[str, pd.DataFrame]):
    names = list(raters.keys())
    # Align on shared row ids so agreement is computed on the exact same items.
    merged = None
    for name in names:
        df = raters[name][["id", "plausibility_1_5"]].rename(columns={"plausibility_1_5": name})
        merged = df if merged is None else merged.merge(df, on="id", how="inner")

    merged = merged.dropna()
    for name in names:
        merged[name] = pd.to_numeric(merged[name], errors="coerce")
    merged = merged.dropna()

    if len(merged) == 0:
        print("\nNo overlapping fully-rated rows across raters -- cannot compute agreement.")
        return

    print(f"\n=== Inter-rater agreement across {len(names)} raters ({len(merged)} shared rows) ===")

    if len(names) == 2:
        from sklearn.metrics import cohen_kappa_score

        kappa = cohen_kappa_score(merged[names[0]].astype(int), merged[names[1]].astype(int))
        print(f"Cohen's kappa ({names[0]} vs {names[1]}): {kappa:.3f}")
    else:
        # Fleiss' kappa, computed by hand (no direct sklearn implementation).
        categories = sorted(set(merged[names].values.flatten().astype(int)))
        counts = merged[names].apply(
            lambda row: pd.Series([sum(row == c) for c in categories], index=categories), axis=1
        )
        n_raters = len(names)
        n_items = len(merged)
        p_i = ((counts**2).sum(axis=1) - n_raters) / (n_raters * (n_raters - 1))
        p_bar = p_i.mean()
        p_j = counts.sum(axis=0) / (n_items * n_raters)
        p_e = (p_j**2).sum()
        kappa = (p_bar - p_e) / (1 - p_e) if p_e != 1 else float("nan")
        print(f"Fleiss' kappa ({', '.join(names)}): {kappa:.3f}")

    print("\nCorrelation matrix (plausibility scores across raters):")
    print(merged[names].corr().round(3))


def main():
    raters = load_rater_files()
    if not raters:
        print(
            f"No human_eval_rater_*.csv files found in {EVAL_DIR}. "
            "Copy human_eval_template.csv to human_eval_rater_<name>.csv, fill in plausibility_1_5, "
            "and re-run this script -- see HUMAN_EVAL_INSTRUCTIONS.txt."
        )
        return

    for name, df in raters.items():
        descriptive_stats(name, df)

    if len(raters) >= 2:
        agreement_stats(raters)
    else:
        print(
            "\nOnly one rater file found -- reporting solo descriptive stats only. "
            "Add more human_eval_rater_*.csv files for inter-rater agreement."
        )


if __name__ == "__main__":
    main()
