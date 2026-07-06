from groq import Groq

from ..config import settings

_client: Groq | None = None
_client_checked = False

GENERIC_REASON_MARKER = "No bespoke risk rule exists for this category"


def _get_client() -> Groq | None:
    global _client, _client_checked
    if not _client_checked:
        _client_checked = True
        if settings.groq_api_key:
            _client = Groq(api_key=settings.groq_api_key)
    return _client


def _build_prompt(clause_type: str, risk_level: str, risk_reason: str, clause_text: str) -> str:
    excerpt = clause_text[:500]
    guidance = (
        "No automated risk rule exists for this category -- give generic, honest advice to have "
        "it reviewed manually. Do NOT invent specific legal analysis this system doesn't actually "
        "have."
        if GENERIC_REASON_MARKER in risk_reason
        else "Give specific, practical advice tied to the reason given."
    )
    return (
        f'A contract clause was classified as "{clause_type}" with risk level "{risk_level}".\n'
        f"Reason: {risk_reason}\n"
        f'Clause excerpt: "{excerpt}"\n\n'
        f"Write ONE short, actionable recommendation (max 25 words) for a contract reviewer. "
        f"{guidance} Respond with ONLY the recommendation sentence, nothing else."
    )


def generate_recommendation(
    clause_type: str, risk_level: str | None, risk_reason: str | None, clause_text: str
) -> str | None:
    """One-sentence actionable recommendation via Groq. Best-effort: returns None on any failure
    (missing API key, rate limit, network error) rather than raising -- this is an enhancement on
    top of the classification, not core path, and classify must not fail if Groq is unreachable.
    """
    if risk_level is None or risk_reason is None:
        return None

    client = _get_client()
    if client is None:
        return None

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "user", "content": _build_prompt(clause_type, risk_level, risk_reason, clause_text)}
            ],
            temperature=0.3,
            max_completion_tokens=64,
        )
        text = (response.choices[0].message.content or "").strip()
        return text or None
    except Exception:
        return None
