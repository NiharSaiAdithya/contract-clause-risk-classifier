from pathlib import Path

from transformers import AutoModelForSequenceClassification, AutoTokenizer, pipeline

MODEL_DIR = Path(__file__).resolve().parents[3] / "ml" / "models" / "distilbert-clause-type"

_pipeline = None


def get_classifier_pipeline():
    global _pipeline
    if _pipeline is None:
        if not (MODEL_DIR / "config.json").exists():
            raise RuntimeError(
                f"No fine-tuned model found at {MODEL_DIR}. "
                "Run ml/notebooks/finetune_clause_classifier.ipynb first."
            )
        model = AutoModelForSequenceClassification.from_pretrained(str(MODEL_DIR))
        tokenizer = AutoTokenizer.from_pretrained(str(MODEL_DIR))
        _pipeline = pipeline(
            "text-classification", model=model, tokenizer=tokenizer, top_k=None, truncation=True
        )
    return _pipeline
