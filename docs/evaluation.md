# Evaluation — Weeks 16-17

## Methodology note

Every number in this document comes from a real saved artifact under `ml/data/eval/`, not a
chat-pasted Colab summary. The held-out validation set (`val_df.csv`, 1518 examples) was
reconstructed locally from `ml/data/master_clauses.csv` using the exact same deterministic
data-prep pipeline as the training notebook (rarest-first dedup order, `random_state=42`
throughout — see `ml/scripts/build_eval_dataset.py`). The recomputed macro/weighted F1 (0.8202 /
0.8618) matched the Colab-reported numbers (0.82 / 0.86) almost exactly, confirming the
reconstruction is faithful before anything downstream was built on top of it. All three
evaluations below (fine-tuned model, zero-shot baseline) run against this identical set of 1518
clauses, so the comparison is apples-to-apples.

## 1. Classification metrics (fine-tuned DistilBERT vs. zero-shot LLM baseline)

The zero-shot baseline prompts `llama-3.1-8b-instant` (Groq) with the clause text and the full
26-category list, with no fine-tuning at all (`ml/scripts/zero_shot_baseline.py`) — it quantifies
what fine-tuning actually contributes over a general-purpose LLM's prior knowledge.

| Clause type | Support | Fine-tuned F1 | Zero-shot F1 | Fine-tuned P/R |
|---|---|---|---|---|
| Limitation of Liability | 124 | 0.97 | 0.90 | 0.98 / 0.96 |
| Audit Rights | 121 | 0.96 | 0.90 | 0.94 / 0.97 |
| Anti-Assignment | 114 | 0.91 | 0.88 | 0.91 / 0.92 |
| Insurance | 105 | 0.98 | 0.94 | 0.95 / 1.00 |
| Governing Law | 89 | 0.99 | 0.98 | 0.99 / 0.99 |
| Revenue/Profit Sharing | 77 | 0.93 | 0.87 | 0.88 / 0.97 |
| Post-Termination Services | 76 | 0.84 | 0.52 | 0.92 / 0.78 |
| Minimum Commitment | 75 | 0.88 | 0.59 | 0.93 / 0.84 |
| License Grant | 72 | 0.70 | 0.41 | 0.73 / 0.67 |
| Rofr/Rofo/Rofn | 67 | 0.88 | 0.09 | 0.88 / 0.88 |
| Exclusivity | 64 | 0.65 | 0.27 | 0.65 / 0.66 |
| Other | 58 | 0.68 | 0.14 | 0.81 / 0.59 |
| Ip Ownership Assignment | 57 | 0.93 | 0.84 | 0.88 / 1.00 |
| Non-Transferable License | 46 | 0.76 | 0.22 | 0.79 / 0.74 |
| Non-Compete | 43 | 0.70 | 0.52 | 0.69 / 0.72 |
| Termination | 43 | 0.89 | 0.43 | 0.82 / 0.98 |
| Change Of Control | 42 | 0.82 | 0.52 | 0.81 / 0.83 |
| Auto-Renewal | 39 | 0.97 | 0.89 | 0.97 / 0.97 |
| Volume Restriction | 33 | 0.84 | 0.15 | 0.82 / 0.85 |
| Warranty Duration | 33 | 0.90 | 0.69 | 0.88 / 0.91 |
| Covenant Not To Sue | 31 | 0.97 | 0.18 | 0.97 / 0.97 |
| Competitive Restriction Exception | 23 | 0.48 | 0.00 | 0.42 / 0.57 |
| Irrevocable Or Perpetual License | 23 | 0.80 | 0.36 | 0.69 / 0.96 |
| Liquidated Damages | 23 | 0.60 | 0.55 | 0.65 / 0.57 |
| Affiliate License-Licensee | 20 | 0.41 | 0.00 | 0.50 / 0.35 |
| Joint Ip Ownership | 20 | 0.87 | 0.86 | 0.89 / 0.85 |
| **Macro avg** | 1518 | **0.82** | **0.53** | 0.82 / 0.83 |
| **Weighted avg** | 1518 | **0.86** | **0.62** | 0.86 / 0.86 |
| **Accuracy** | 1518 | **0.86** | **0.64** | — |

**What fine-tuning buys**: +0.29 macro F1, +0.24 weighted F1, +0.22 accuracy over zero-shot. But
the gain isn't uniform — it's concentrated in a specific, explainable pattern:

- On categories whose name is largely self-explanatory in plain English (Governing Law, Insurance,
  Anti-Assignment, Audit Rights, Limitation of Liability), the zero-shot LLM is already close to
  the fine-tuned model (within 0.01-0.08 F1) — a general-purpose LLM's world knowledge already
  covers "what does a governing-law clause look like."
- On categories that require CUAD-specific/legal-jargon knowledge the LLM has no strong prior for,
  fine-tuning is the difference between a working classifier and a non-functional one:
  **Rofr/Rofo/Rofn** (0.88 vs. 0.09 — an acronym for "Right of First Refusal/Offer/Negotiation"
  the zero-shot model evidently doesn't reliably parse), **Covenant Not To Sue** (0.97 vs. 0.18),
  **Competitive Restriction Exception** (0.48 vs. **0.00** — the zero-shot model never once
  produced this label correctly), and **Affiliate License-Licensee** (0.41 vs. 0.00).

This is the paper-relevant finding: fine-tuning isn't a uniform multiplier, it specifically rescues
the categories a general LLM has no domain prior for.

## 1a. Legal-domain baseline (legal-BERT vs. fine-tuned DistilBERT)

`ml/notebooks/finetune_legal_bert_baseline.ipynb` fine-tunes `nlpaueb/legal-bert-base-uncased` —
byte-identical data pipeline to the production DistilBERT notebook (same categories, same
rarest-first dedup, same synthetic augmentation, same `val_df.csv`) with only the base model
swapped, isolating one variable: does legal-domain pretraining help. Report saved to
`ml/data/eval/legal_bert_classification_report.json`; internally verified with code before
trusting it — support column sums to exactly 1518, confusion-matrix row sums match support
exactly, and every recomputed aggregate (macro/weighted P/R/F1, accuracy from the confusion
matrix diagonal) matches the reported numbers.

| Model | Macro F1 | Weighted F1 | Accuracy |
|---|---|---|---|
| Zero-shot LLM (no fine-tuning) | 0.53 | 0.62 | 0.64 |
| DistilBERT (fine-tuned, production model) | 0.82 | 0.86 | 0.86 |
| **Legal-BERT (fine-tuned)** | **0.85** | **0.89** | **0.89** |

Legal-domain pretraining gives a real, meaningful lift over DistilBERT — larger than the entire
gain from the earlier data-augmentation work (+0.01 macro F1). The improvement is not uniform:

| Category | DistilBERT F1 | Legal-BERT F1 | Δ |
|---|---|---|---|
| Competitive Restriction Exception | 0.48 | 0.62 | +0.14 |
| Other | 0.68 | 0.82 | +0.14 |
| Non-Compete | 0.70 | 0.80 | +0.10 |
| Liquidated Damages | 0.60 | 0.70 | +0.10 |
| Affiliate License-Licensee | 0.41 | 0.50 | +0.09 |
| Exclusivity | 0.65 | 0.72 | +0.07 |
| Termination | 0.89 | 0.95 | +0.06 |

The five biggest gains are *exactly* the categories flagged as weakest throughout Weeks 12-17 —
the same licensing/restriction confusion cluster the LLM data augmentation targeted. Legal-domain
pretraining appears to supply the nuanced legal vocabulary needed to disambiguate these categories
in a way general-domain DistilBERT and the synthetic augmentation only partially closed. The
handful of small losses (Insurance -0.01, Auto-Renewal -0.01, Non-Transferable License -0.02,
Joint Ip Ownership -0.04, Ip Ownership Assignment -0.04) are all on categories that were already
near-ceiling under DistilBERT, so there was little room to lose.

**Deployment decision: DistilBERT stays the production model.** Real per-clause classify+explain
latency was measured for both models (same 3 test clauses, same machine, same SHAP
`PartitionExplainer` pipeline): DistilBERT averages **24.2s/clause**, legal-BERT averages
**40.7s/clause** — a **1.68x slowdown**, almost entirely in the SHAP explanation step (raw
classification is fast for both, ~0.1s; SHAP's cost scales with model size since it requires many
forward passes). For a 15-clause contract that's roughly 6 minutes of analysis time vs. 10 minutes.
Given this system's explainability-first design (Weeks 8-9) already accepts a real latency cost for
per-token SHAP attribution, adding another 68% on top of that for a 3-point accuracy gain was
judged not worth it for the live product. Legal-BERT is reported here as a paper baseline
demonstrating headroom from legal-domain pretraining, not deployed. Paper framing: DistilBERT was
the right choice for a real-time explainable pipeline; legal-BERT shows there's more accuracy
available if the latency budget allows for it in future work.

## 2. Confusion-cluster analysis (fine-tuned model)

Parsed from `confusion_matrix.csv` with code (not read by eye — a 26x26 grid is too error-prone
manually). The fine-tuned model's errors are not evenly spread across 26 independent weak spots —
they cluster almost entirely around one semantic neighborhood: **licensing and competitive
restriction** categories, which genuinely overlap in real contract language (an "exclusive license"
clause *is* both a License Grant and an Exclusivity clause).

| Pair | Combined misclassifications |
|---|---|
| Exclusivity ↔ License Grant | 14 |
| Competitive Restriction Exception ↔ Exclusivity | 10 |
| Competitive Restriction Exception ↔ Non-Compete | 9 |
| Exclusivity ↔ Non-Compete | 8 |
| Anti-Assignment ↔ Change Of Control | 8 |
| Affiliate License-Licensee ↔ License Grant | 7 |
| Audit Rights ↔ Post-Termination Services | 7 |
| License Grant ↔ Non-Transferable License | 7 |

This matches and extends the earlier post-Weeks-13 finding: License Grant/Exclusivity was the
single biggest pair, and the LLM-assisted contrastive data augmentation (see project memory —
`ml/scripts/augment_data.py`) targeted exactly this cluster. The augmentation's real, measured
effect was a **partial tradeoff**, not a clean win: License Grant↔Exclusivity improved (17→14
combined misclassifications across the pre/post-augmentation retrains), while Competitive
Restriction Exception↔Non-Compete — a satellite of the same cluster — got slightly worse (7→9).
Reported here honestly rather than only citing the improved pair.

## 3. Human-eval study — deferred

A SHAP explainability human-eval study was designed and partially built: `ml/scripts/
build_human_eval_sample.py` generated a stratified 26-clause sample (mixing correct-high-confidence,
correct-low-confidence, and incorrect predictions across categories) with real SHAP
top-contributing-token explanations, a plain-English category reference guide
(`ml/data/eval/CATEGORY_GUIDE.md`) so rating doesn't require legal expertise, and an analysis
script (`ml/scripts/analyze_human_eval.py`) that reports descriptive stats solo or inter-rater
agreement (Cohen's/Fleiss' kappa) if multiple raters participate.

**This was deliberately deprioritized** to focus effort on finishing the rest of the project first
(Weeks 18-19/20 and the two paper-strengthening additions — a recommendation-generation feature and
a legal-domain BERT baseline comparison). The rating template and instructions remain in
`ml/data/eval/` and can be picked back up later without rebuilding anything, if time allows before
the paper draft (Weeks 21-24).

## Summary

This evaluation package establishes, with real saved artifacts rather than restated numbers:
a fine-tuned DistilBERT clause classifier at 0.82 macro F1 / 0.86 weighted F1 / 0.86 accuracy
across 26 categories; a quantified, mechanistically-explained advantage over a zero-shot LLM
baseline (+0.29 macro F1, concentrated in jargon-heavy categories); a legal-domain pretraining
comparison showing legal-BERT outperforms DistilBERT by a wider margin than the data augmentation
work achieved (0.85 vs. 0.82 macro F1), concentrated on the same weak categories the augmentation
targeted; and a precise, code-verified confusion-cluster analysis showing where the model's
remaining errors live and why (semantically overlapping licensing/restriction clause types),
including an honest accounting of the prior data augmentation's partial tradeoff rather than an
oversold clean win. Together with the (currently deferred) human-eval study design, this is the
evidence base Weeks 21-24's paper draft will build its results section on.
