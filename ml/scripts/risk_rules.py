"""Rule-derived risk labeling.

These are deliberately simple, checkable heuristics (per the master plan: "define 2-3 concrete,
rule-checkable risk criteria... be upfront that risk labels are rule-derived + human-verified, not
independently expert-annotated"). They produce a first-pass label; a sample gets hand-verified
separately (see human_verify_sample.csv produced by the data-prep notebook).

Bespoke rules exist for 4 categories (Termination, Auto-Renewal, Governing Law, Limitation of
Liability). The other 21 well-supported categories use `score_generic_presence` -- a placeholder,
not a nuanced judgment, because for most of them (e.g. "Rofr/Rofo/Rofn") there isn't a strong basis
for a specific 2-3-criteria rule. This is a known limitation, not an oversight.
"""

import re

from cuad_categories import CATEGORIES, OTHER_LABEL

NOTICE_DAYS_PATTERN = re.compile(r"(\d+)\s*(?:calendar\s*)?day", re.IGNORECASE)
NOTICE_WORD_PATTERN = re.compile(r"\bnotice\b", re.IGNORECASE)
NO_NOTICE_PATTERN = re.compile(r"without\s+(?:prior\s+)?notice|no\s+notice", re.IGNORECASE)
CAP_LANGUAGE_PATTERN = re.compile(
    r"shall not exceed|maximum (?:aggregate )?liability|liability shall be limited|"
    r"limited to the (?:amount|fees)|cap(?:ped)? at",
    re.IGNORECASE,
)

ESTABLISHED_JURISDICTIONS = {
    "delaware", "new york", "california", "england", "wales", "ireland",
    "singapore", "hong kong", "illinois", "texas", "nevada",
}


def _clean(value) -> str:
    """CUAD's CSV has NaN (float) cells for missing values, not empty strings."""
    return value if isinstance(value, str) else ""


def _extract_notice_days(text: str) -> int | None:
    match = NOTICE_DAYS_PATTERN.search(_clean(text))
    return int(match.group(1)) if match else None


def score_termination(clause_text: str, cuad_answer: str) -> str:
    """No termination-for-convenience right at all = low risk (nothing to worry about).
    Right exists but no notice-period language (or explicit "without notice" wording) = high risk
    (unilateral, no warning). Right exists with a notice period mentioned = medium risk."""
    if not _clean(cuad_answer).strip().lower().startswith("y"):
        return "low"
    text = _clean(clause_text)
    if NO_NOTICE_PATTERN.search(text):
        return "high"
    if NOTICE_WORD_PATTERN.search(text) or _extract_notice_days(text):
        return "medium"
    return "high"


def score_auto_renewal(renewal_text: str, renewal_answer: str, notice_text: str) -> str:
    """No renewal-term clause = low risk (nothing auto-renews).
    Renewal exists with >=60 days notice to opt out = low risk.
    Renewal exists with a short/unspecified notice window = high risk (silent auto-renewal)."""
    answer = _clean(renewal_answer).strip()
    if not answer or answer.lower().startswith("n"):
        return "low"

    days = _extract_notice_days(notice_text) or _extract_notice_days(renewal_text)
    if days is None:
        return "high"
    if days >= 60:
        return "low"
    if days >= 30:
        return "medium"
    return "high"


def score_governing_law(clause_text: str) -> str:
    """No jurisdiction named = high risk (ambiguous). A well-established commercial
    jurisdiction named = low risk. Anything else named = medium risk (simplified proxy --
    a true "inconvenient for one party" judgment needs party-location context CUAD doesn't
    provide, so this is a known limitation of the rule-derived label)."""
    text = _clean(clause_text).strip().lower()
    if not text:
        return "high"
    if any(jurisdiction in text for jurisdiction in ESTABLISHED_JURISDICTIONS):
        return "low"
    return "medium"


def score_limitation_of_liability(
    clause_text: str, cap_answer: str = "", uncapped_answer: str = ""
) -> str:
    """Explicitly uncapped liability = high risk. Cap language found in the clause text (or a
    CUAD "Cap On Liability=Yes" answer) = low risk. Neither signal present = medium (ambiguous --
    at inference time on a real clause we only have the text itself, not a separate Yes/No
    answer, so this falls back to text-based detection the same way score_auto_renewal does for
    notice periods)."""
    if _clean(uncapped_answer).strip().lower().startswith("y"):
        return "high"
    if CAP_LANGUAGE_PATTERN.search(_clean(clause_text)):
        return "low"
    if _clean(cap_answer).strip().lower().startswith("y"):
        return "low"
    return "medium"


def score_generic_presence() -> str:
    """Placeholder for categories without a bespoke rule: presence of the clause is flagged for
    review (medium). Every example scored here is, by construction, a clause we already know
    exists (extracted because a labeled span exists), so this always returns "medium" -- an
    honest placeholder, not a nuanced judgment. See module docstring."""
    return "medium"


def reason_for_risk(clause_type: str, clause_text: str) -> str:
    """Plain-English explanation of which risk-rule branch fired, for display alongside
    `score_risk_for_inference`'s output. Mirrors that function's dispatch exactly (same
    CATEGORIES[...]["risk_fn"] lookup, same inference-time assumptions), but returns a sentence
    instead of a risk level. Purely additive -- does not change any existing function's signature,
    since ml/scripts/build_eval_dataset.py already imports score_termination/score_auto_renewal/
    score_governing_law/score_limitation_of_liability directly for the Weeks 16-17 eval artifacts.
    """
    if clause_type == OTHER_LABEL or clause_type not in CATEGORIES:
        return "Not a recognized clause type."

    risk_fn = CATEGORIES[clause_type]["risk_fn"]
    text = _clean(clause_text)

    if risk_fn == "termination":
        if NO_NOTICE_PATTERN.search(text):
            return (
                "Termination right exists with explicit 'without notice' language -- no warning "
                "period before termination."
            )
        if NOTICE_WORD_PATTERN.search(text) or _extract_notice_days(text):
            return "Termination right exists with a notice period mentioned in the clause text."
        return "Termination right exists but no notice period is specified in the clause text."

    if risk_fn == "auto_renewal":
        days = _extract_notice_days(text)
        if days is None:
            return "Auto-renewal clause with no clear opt-out notice period specified."
        if days >= 60:
            return f"Auto-renewal clause with a {days}-day opt-out notice period before renewal."
        return f"Auto-renewal clause with a short ({days}-day) opt-out notice period before renewal."

    if risk_fn == "governing_law":
        text_lower = text.strip().lower()
        if not text_lower:
            return "No governing jurisdiction is specified in the clause text."
        if any(jurisdiction in text_lower for jurisdiction in ESTABLISHED_JURISDICTIONS):
            return "Governed by a well-established commercial jurisdiction."
        return "Governed by a jurisdiction outside the commonly-used commercial set."

    if risk_fn == "limitation_of_liability":
        if CAP_LANGUAGE_PATTERN.search(text):
            return "Liability cap language is present in the clause text."
        return "No explicit liability cap language was found in the clause text."

    return "No bespoke risk rule exists for this category -- flagged generically for manual review."


def score_risk_for_inference(clause_type: str, clause_text: str) -> str | None:
    """Risk scoring for a real classified clause (not CUAD training data).

    CUAD training rows have a separate "-Answer" column (was this clause type even present?)
    and, for renewals/liability, a separate companion column. Neither exists here -- the clause
    was already classified as `clause_type`, so the answer is implicitly "yes", and any
    supporting language (notice period, cap language) is expected to live in the same clause text
    rather than a separately-annotated field. Returns None for "Other" -- risk only applies to a
    known type. Dispatches via CATEGORIES so adding a category later doesn't require editing this.
    """
    if clause_type == OTHER_LABEL or clause_type not in CATEGORIES:
        return None

    risk_fn = CATEGORIES[clause_type]["risk_fn"]
    if risk_fn == "termination":
        return score_termination(clause_text, "Yes")
    if risk_fn == "auto_renewal":
        return score_auto_renewal(clause_text, "Yes", clause_text)
    if risk_fn == "governing_law":
        return score_governing_law(clause_text)
    if risk_fn == "limitation_of_liability":
        return score_limitation_of_liability(clause_text)
    return score_generic_presence()
