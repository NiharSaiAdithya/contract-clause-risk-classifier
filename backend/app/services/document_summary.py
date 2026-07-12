from groq import Groq

from ..config import settings

_client: Groq | None = None
_client_checked = False


def _get_client() -> Groq | None:
    global _client, _client_checked
    if not _client_checked:
        _client_checked = True
        if settings.groq_api_key:
            _client = Groq(api_key=settings.groq_api_key)
    return _client


def _build_prompt(clauses: list[dict]) -> str:
    counts = {"high": 0, "medium": 0, "low": 0}
    for clause in clauses:
        if clause["risk_level"] in counts:
            counts[clause["risk_level"]] += 1

    lines = [
        f'- "{c["clause_type"]}" ({c["risk_level"] or "unscored"} risk)'
        + (f': {c["risk_rationale"]}' if c["risk_rationale"] else "")
        for c in clauses
    ]
    return (
        f"A contract with {len(clauses)} clauses was analyzed: {counts['high']} high risk, "
        f"{counts['medium']} medium risk, {counts['low']} low risk. Clause breakdown:\n"
        + "\n".join(lines)
        + "\n\nWrite a short executive summary (3-4 sentences, plain English, no legalese) of this "
        "contract's overall risk profile for someone who hasn't read it. Mention the highest-risk "
        "areas by name. Respond with ONLY the summary, nothing else."
    )


def generate_document_summary(clauses: list[dict]) -> str | None:
    """Plain-English executive summary of a whole contract's risk profile via Groq. Best-effort:
    returns None on any failure (missing API key, rate limit, network error) rather than raising --
    this is an enhancement on top of classification, not core path.
    """
    if not clauses:
        return None

    client = _get_client()
    if client is None:
        return None

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": _build_prompt(clauses)}],
            temperature=0.3,
            max_completion_tokens=200,
        )
        text = (response.choices[0].message.content or "").strip()
        return text or None
    except Exception:
        return None
