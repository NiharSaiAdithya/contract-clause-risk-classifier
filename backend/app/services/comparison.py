from dataclasses import dataclass

RISK_ORDER = {"high": 3, "medium": 2, "low": 1}


@dataclass
class ClauseTypeComparison:
    clause_type: str
    risk_a: str | None
    risk_b: str | None
    status: str  # "both" | "only_in_a" | "only_in_b"
    risk_changed: bool


def _worst_risk_per_type(clauses: list[dict]) -> dict[str, str | None]:
    """clauses: [{"clause_type": str, "risk_level": str | None}, ...] -- worst risk level per
    type when a type appears more than once in the same document (a lawyer's real question is
    "is there ANY high-risk clause of this type," not an average)."""
    worst: dict[str, str | None] = {}
    for clause in clauses:
        clause_type = clause["clause_type"]
        risk = clause["risk_level"]
        if clause_type not in worst:
            worst[clause_type] = risk
            continue
        current = worst[clause_type]
        if RISK_ORDER.get(risk, 0) > RISK_ORDER.get(current, 0):
            worst[clause_type] = risk
    return worst


def compare_documents(clauses_a: list[dict], clauses_b: list[dict]) -> list[ClauseTypeComparison]:
    worst_a = _worst_risk_per_type(clauses_a)
    worst_b = _worst_risk_per_type(clauses_b)

    all_types = sorted(set(worst_a) | set(worst_b))
    results = []
    for clause_type in all_types:
        risk_a = worst_a.get(clause_type)
        risk_b = worst_b.get(clause_type)
        in_a = clause_type in worst_a
        in_b = clause_type in worst_b

        if in_a and in_b:
            status = "both"
        elif in_a:
            status = "only_in_a"
        else:
            status = "only_in_b"

        results.append(
            ClauseTypeComparison(
                clause_type=clause_type,
                risk_a=risk_a,
                risk_b=risk_b,
                status=status,
                risk_changed=(status == "both" and risk_a != risk_b),
            )
        )
    return results
