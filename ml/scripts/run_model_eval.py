"""Runs the deployed model (ml/models/distilbert-clause-type/) over the locally-reconstructed
val_df.csv (see build_eval_dataset.py) and saves real evaluation artifacts -- the classification
report / confusion matrix previously only existed as chat-pasted Colab output.

Model loading mirrors backend/app/services/classifier.py (same AutoModel/AutoTokenizer/pipeline
pattern), run on CPU since this is inference-only, not training.

Prints macro/weighted F1 for a sanity check against the Colab-reported 0.82/0.86 -- a big gap here
would mean the local val_df reconstruction doesn't actually match what Colab trained/evaluated on
(package version drift, split mismatch, etc.), not a real finding about the model.
"""

import json
from pathlib import Path

import pandas as pd
from sklearn.metrics import classification_report, confusion_matrix
from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

MODEL_DIR = Path(__file__).resolve().parents[1] / "models" / "distilbert-clause-type"
EVAL_DIR = Path(__file__).resolve().parents[1] / "data" / "eval"
VAL_DF_PATH = EVAL_DIR / "val_df.csv"


def main():
    val_df = pd.read_csv(VAL_DF_PATH)
    print(f"Loaded {len(val_df)} val examples")

    model = AutoModelForSequenceClassification.from_pretrained(str(MODEL_DIR))
    tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
    clf = pipeline(
        "text-classification", model=model, tokenizer=tokenizer, truncation=True, device=-1
    )

    texts = val_df["text"].tolist()
    results = clf(texts, batch_size=32, truncation=True)

    predicted_labels = [r["label"] for r in results]
    confidences = [r["score"] for r in results]

    val_df = val_df.copy()
    val_df["predicted_label"] = predicted_labels
    val_df["confidence"] = confidences
    val_df["correct"] = val_df["clause_type"] == val_df["predicted_label"]

    EVAL_DIR.mkdir(parents=True, exist_ok=True)
    predictions_path = EVAL_DIR / "val_predictions.csv"
    val_df.to_csv(predictions_path, index=False)
    print(f"Saved predictions to {predictions_path}")

    labels = sorted(val_df["clause_type"].unique())
    report = classification_report(
        val_df["clause_type"], val_df["predicted_label"], labels=labels, output_dict=True, zero_division=0
    )
    report_path = EVAL_DIR / "classification_report.json"
    report_path.write_text(json.dumps(report, indent=2))
    print(f"Saved classification report to {report_path}")

    cm = confusion_matrix(val_df["clause_type"], val_df["predicted_label"], labels=labels)
    cm_df = pd.DataFrame(cm, index=labels, columns=labels)
    cm_path = EVAL_DIR / "confusion_matrix.csv"
    cm_df.to_csv(cm_path)
    print(f"Saved confusion matrix to {cm_path}")

    macro_f1 = report["macro avg"]["f1-score"]
    weighted_f1 = report["weighted avg"]["f1-score"]
    accuracy = report["accuracy"]
    print(f"\nMacro F1: {macro_f1:.4f}  (Colab-reported: 0.82)")
    print(f"Weighted F1: {weighted_f1:.4f}  (Colab-reported: 0.86)")
    print(f"Accuracy: {accuracy:.4f}  (Colab-reported: 0.86)")


if __name__ == "__main__":
    main()
