"""Few-shot LLM-generated data augmentation for the License Grant / Exclusivity / Competitive
Restriction Exception / Non-Compete confusion cluster (see the real Colab evaluation's confusion
matrix -- these 4 categories account for the largest misclassification pairs).

v2 (rebuilt after a peer critique of v1): v1 used zero-shot instructions asking for short (1-3
sentence) clauses, which produced templated, overly-clean synthetic text ("The Licensor grants...")
that didn't match the length/complexity of real CUAD clauses. This version:
  - Uses **few-shot prompting**: 3 real CUAD clauses of the target category are shown to the model
    as exemplars, and it's asked to write NEW clauses with the same legal meaning but different
    wording/scenario -- grounds style and complexity in real legal drafting instead of the model's
    zero-shot default.
  - Targets ~80-150 word clauses with realistic complexity (cross-references, defined terms,
    conditions/exceptions) instead of short generic sentences.
  - Filters out near-duplicates of the exemplars themselves (a real risk of few-shot prompting --
    the model can just paraphrase-copy the example instead of generating something new).

Uses Groq (llama-3.1-8b-instant) purely as a one-time text generator -- it is never fine-tuned.
Prompts stay *contrastive*: each category is told to lean into its own distinguishing language and
avoid the language that causes confusion with its sibling categories.

Output is tagged with source="synthetic_llm" so it's never confused with real CUAD data, and is
merged into a training set only -- never a validation split (see
finetune_clause_classifier.ipynb, where it's appended after the train/val split).
"""

import ast
import json
import os
import random
import time
from pathlib import Path

import pandas as pd
from dotenv import load_dotenv
from groq import Groq

import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cuad_categories import CATEGORIES, resolve_column  # noqa: E402

ENV_PATH = Path(__file__).resolve().parents[2] / "backend" / ".env"
MASTER_CSV_PATH = Path(__file__).resolve().parents[1] / "data" / "master_clauses.csv"
OUTPUT_PATH = Path(__file__).resolve().parents[1] / "data" / "synthetic_augmentation.csv"

# Wider bounds than v1 -- targeting ~80-150 words (roughly 500-1100 characters) instead of 1-3
# short sentences.
MIN_LENGTH = 250
MAX_LENGTH = 1400

BATCH_SIZE = 6  # smaller than v1's 15 -- longer clauses eat completion tokens faster
MAX_BATCH_ATTEMPTS = 25
NUM_EXEMPLARS = 3
RANDOM_SEED = 42

CONTRASTIVE_INSTRUCTIONS = {
    "License Grant": (
        "The new clauses must grant a PLAIN, ORDINARY, non-exclusive license -- they must NOT "
        "mention exclusivity, perpetual/irrevocable terms, affiliates, or transfer restrictions."
    ),
    "Exclusivity": (
        "The new clauses must clearly establish an EXCLUSIVE arrangement, using language such as "
        "'exclusive', 'sole', 'no other party', or 'shall not appoint any other'."
    ),
    "Competitive Restriction Exception": (
        "The new clauses must carve out an EXCEPTION to a non-compete or exclusivity restriction, "
        "using framing such as 'notwithstanding the foregoing', 'except for', 'provided that', or "
        "'shall not apply to'."
    ),
    "Non-Compete": (
        "The new clauses must establish a NON-COMPETE restriction with NO exceptions or carve-outs "
        "mentioned, restricting a party from competing within a defined time period and geography."
    ),
}

TARGET_COUNTS = {
    "License Grant": 80,
    "Exclusivity": 80,
    "Competitive Restriction Exception": 40,
    "Non-Compete": 40,
}


def _parse_spans(cell_value) -> list[str]:
    if pd.isna(cell_value) or not str(cell_value).strip():
        return []
    try:
        parsed = ast.literal_eval(cell_value)
        if isinstance(parsed, list):
            return [str(s).strip() for s in parsed if str(s).strip()]
    except (ValueError, SyntaxError):
        pass
    return [str(cell_value).strip()] if str(cell_value).strip() else []


def load_exemplars(clause_type: str, df: pd.DataFrame) -> list[str]:
    """Pick a few real, reasonably clean CUAD examples to use as few-shot exemplars."""
    column = resolve_column(df.columns, CATEGORIES[clause_type]["columns"]["text_column"])
    candidates = []
    for cell in df[column]:
        for span in _parse_spans(cell):
            # Avoid redacted ("[***]") or extreme-length spans as exemplars -- want clean,
            # representative examples, not edge cases.
            if "[***]" in span or not (80 <= len(span) <= 600):
                continue
            candidates.append(span)

    random.Random(RANDOM_SEED).shuffle(candidates)
    return candidates[:NUM_EXEMPLARS]


def build_prompt(clause_type: str, exemplars: list[str], n: int) -> str:
    exemplar_block = "\n".join(f'{i + 1}. "{ex}"' for i, ex in enumerate(exemplars))
    return (
        f"Here are {len(exemplars)} real clauses from commercial contracts, all examples of a "
        f'"{clause_type}" clause:\n{exemplar_block}\n\n'
        f"Write {n} NEW, DIFFERENT clauses that are also clearly examples of a \"{clause_type}\" "
        "clause -- same legal meaning and function as the examples above, but different wording, "
        "different company/party names, and different specific details (dollar amounts, time "
        "periods, section references, etc.). Do NOT copy the example clauses or lightly reword "
        "them -- generate genuinely new clauses. Each clause should read like a realistic excerpt "
        "from a commercial contract between two companies: formal legal drafting style, "
        "approximately 80-150 words, and where natural, include realistic complexity such as "
        "cross-references (e.g. 'as set forth in Section 5.2'), defined terms, or conditions/"
        f"exceptions. {CONTRASTIVE_INSTRUCTIONS[clause_type]} "
        'Respond with ONLY a JSON object of the form {"clauses": ["...", "...", ...]} -- a FLAT '
        "array of plain strings, one per clause. Do NOT nest objects, do NOT group multiple "
        "clauses into one array element, and do NOT add extra keys -- each array element must be "
        f"a single independent clause as plain text. Include exactly {n} items, no other text."
    )


def _flatten_strings(obj) -> list[str]:
    """Recursively harvest every string value out of a parsed JSON structure. The model
    sometimes wraps a clause in a dict (e.g. {"text": "..."}) or groups several clauses into one
    list instead of returning flat strings -- flattening handles any of these shapes without
    needing to special-case each one. Short label-like strings (e.g. a "Term": "5 years" value
    from a nested "Defined" object) get harvested too, but MIN_LENGTH filters those out downstream.
    """
    if isinstance(obj, str):
        return [obj.strip()] if obj.strip() else []
    if isinstance(obj, dict):
        return [s for v in obj.values() for s in _flatten_strings(v)]
    if isinstance(obj, list):
        return [s for item in obj for s in _flatten_strings(item)]
    return []


def _parse_clauses(raw_text: str) -> list[str]:
    try:
        parsed = json.loads(raw_text)
        clauses = parsed.get("clauses", parsed) if isinstance(parsed, dict) else parsed
        return _flatten_strings(clauses)
    except (json.JSONDecodeError, AttributeError):
        pass
    return [line.strip("- \t") for line in raw_text.splitlines() if line.strip()]


def _is_near_duplicate_of_exemplar(clause: str, exemplars: list[str]) -> bool:
    """Catch the model copying/lightly rewording an exemplar instead of generating something new."""
    clause_words = set(clause.lower().split())
    for exemplar in exemplars:
        exemplar_words = set(exemplar.lower().split())
        if not exemplar_words:
            continue
        overlap = len(clause_words & exemplar_words) / len(exemplar_words)
        if overlap > 0.6:
            return True
    return False


def generate_for_category(client: Groq, clause_type: str, count: int, exemplars: list[str]) -> list[str]:
    seen: set[str] = set()
    cleaned: list[str] = []
    attempts = 0

    while len(cleaned) < count and attempts < MAX_BATCH_ATTEMPTS:
        attempts += 1
        batch_n = min(BATCH_SIZE, count - len(cleaned))
        prompt = build_prompt(clause_type, exemplars, batch_n)
        try:
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.9,
                max_completion_tokens=4096,
            )
        except Exception as exc:  # Groq API errors, transient -- skip this batch, keep going.
            if "rate_limit_exceeded" in str(exc):
                print("  rate limited, waiting 35s before retrying")
                time.sleep(35)
            else:
                print(f"  batch failed ({exc}), continuing")
            continue

        for clause in _parse_clauses(response.choices[0].message.content):
            if not (MIN_LENGTH <= len(clause) <= MAX_LENGTH):
                continue
            if clause in seen:
                continue
            if _is_near_duplicate_of_exemplar(clause, exemplars):
                continue
            seen.add(clause)
            cleaned.append(clause)

    return cleaned[:count]


def main():
    load_dotenv(ENV_PATH)
    api_key = os.environ.get("GROQ_API_KEY")
    if not api_key:
        raise RuntimeError(f"GROQ_API_KEY not found after loading {ENV_PATH}")

    df = pd.read_csv(MASTER_CSV_PATH)
    client = Groq(api_key=api_key)

    rows = []
    for clause_type, count in TARGET_COUNTS.items():
        exemplars = load_exemplars(clause_type, df)
        print(f"\n{clause_type}: using {len(exemplars)} real exemplars")
        for i, ex in enumerate(exemplars):
            print(f"  exemplar {i + 1}: {ex[:150]}")

        clauses = generate_for_category(client, clause_type, count, exemplars)
        print(f"{clause_type}: requested {count}, got {len(clauses)} usable clauses")
        for i, clause in enumerate(clauses[:3]):
            print(f"  sample {i + 1} ({len(clause)} chars): {clause[:200]}")

        for clause in clauses:
            rows.append(
                {
                    "text": clause,
                    "clause_type": clause_type,
                    "risk_level": "medium",  # generic placeholder, matches score_generic_presence
                    "source": "synthetic_llm",
                }
            )

    result_df = pd.DataFrame(rows).drop_duplicates(subset="text").reset_index(drop=True)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    result_df.to_csv(OUTPUT_PATH, index=False)
    print(f"\nSaved {len(result_df)} synthetic examples to {OUTPUT_PATH}")
    print(result_df["clause_type"].value_counts())
    print("\nLength stats:")
    print(result_df["text"].str.len().describe())


if __name__ == "__main__":
    main()
