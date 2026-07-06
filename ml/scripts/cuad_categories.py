"""Maps our clause types to CUAD's master_clauses.csv category columns.

Category names confirmed against the real downloaded master_clauses.csv (Zenodo CUAD_v1.zip), not
just the category_descriptions.csv doc -- some names differ subtly, and 3 of the master plan's
originally-named categories (Indemnification, Confidentiality, Payment Terms) don't exist in CUAD
at all. Exact capitalization is verified at runtime via resolve_column() regardless.

Only categories with >=100 labeled example spans are included as real classes (25 total, after
combining Renewal Term + Notice Period into "Auto-Renewal" and Cap/Uncapped Liability into
"Limitation of Liability"). Categories below that threshold are used only as negative ("Other")
examples -- listed in SPARSE_OTHER_SOURCE_CATEGORIES.
"""

# risk_fn values: "termination", "auto_renewal", "governing_law", "limitation_of_liability",
# or "generic" (placeholder -- see risk_rules.score_generic_presence for why).
CATEGORIES = {
    "Termination": {
        "columns": {
            "text_column": "Termination For Convenience",
            "answer_column": "Termination For Convenience-Answer",
        },
        "risk_fn": "termination",
    },
    "Auto-Renewal": {
        "columns": {
            "text_column": "Renewal Term",
            "answer_column": "Renewal Term-Answer",
            "notice_text_column": "Notice Period To Terminate Renewal",
        },
        "risk_fn": "auto_renewal",
    },
    "Governing Law": {
        "columns": {"text_column": "Governing Law"},
        "risk_fn": "governing_law",
    },
    "Limitation of Liability": {
        "columns": {
            "text_column": "Cap On Liability",
            "answer_column": "Cap On Liability-Answer",
            "uncapped_text_column": "Uncapped Liability",
            "uncapped_answer_column": "Uncapped Liability-Answer",
        },
        "risk_fn": "limitation_of_liability",
    },
    "License Grant": {"columns": {"text_column": "License Grant"}, "risk_fn": "generic"},
    "Audit Rights": {"columns": {"text_column": "Audit Rights"}, "risk_fn": "generic"},
    "Anti-Assignment": {"columns": {"text_column": "Anti-Assignment"}, "risk_fn": "generic"},
    "Insurance": {"columns": {"text_column": "Insurance"}, "risk_fn": "generic"},
    "Post-Termination Services": {"columns": {"text_column": "Post-Termination Services"}, "risk_fn": "generic"},
    "Revenue/Profit Sharing": {"columns": {"text_column": "Revenue/Profit Sharing"}, "risk_fn": "generic"},
    "Minimum Commitment": {"columns": {"text_column": "Minimum Commitment"}, "risk_fn": "generic"},
    "Exclusivity": {"columns": {"text_column": "Exclusivity"}, "risk_fn": "generic"},
    "Rofr/Rofo/Rofn": {"columns": {"text_column": "Rofr/Rofo/Rofn"}, "risk_fn": "generic"},
    "Ip Ownership Assignment": {"columns": {"text_column": "Ip Ownership Assignment"}, "risk_fn": "generic"},
    "Non-Transferable License": {"columns": {"text_column": "Non-Transferable License"}, "risk_fn": "generic"},
    "Non-Compete": {"columns": {"text_column": "Non-Compete"}, "risk_fn": "generic"},
    "Change Of Control": {"columns": {"text_column": "Change Of Control"}, "risk_fn": "generic"},
    "Volume Restriction": {"columns": {"text_column": "Volume Restriction"}, "risk_fn": "generic"},
    "Warranty Duration": {"columns": {"text_column": "Warranty Duration"}, "risk_fn": "generic"},
    "Covenant Not To Sue": {"columns": {"text_column": "Covenant Not To Sue"}, "risk_fn": "generic"},
    "Irrevocable Or Perpetual License": {"columns": {"text_column": "Irrevocable Or Perpetual License"}, "risk_fn": "generic"},
    "Competitive Restriction Exception": {"columns": {"text_column": "Competitive Restriction Exception"}, "risk_fn": "generic"},
    "Liquidated Damages": {"columns": {"text_column": "Liquidated Damages"}, "risk_fn": "generic"},
    "Affiliate License-Licensee": {"columns": {"text_column": "Affiliate License-Licensee"}, "risk_fn": "generic"},
    "Joint Ip Ownership": {"columns": {"text_column": "Joint Ip Ownership"}, "risk_fn": "generic"},
}

# Categories with <100 labeled spans -- too little data for their own class, used as "Other"
# negative examples instead (real clause text, just not one of our tracked types).
SPARSE_OTHER_SOURCE_CATEGORIES = [
    "Most Favored Nation",
    "No-Solicit Of Customers",
    "No-Solicit Of Employees",
    "Non-Disparagement",
    "Price Restrictions",
    "Affiliate License-Licensor",
    "Unlimited/All-You-Can-Eat-License",
    "Source Code Escrow",
    "Third Party Beneficiary",
]

OTHER_LABEL = "Other"


def resolve_column(columns: list[str], expected: str) -> str:
    """Find `expected` in `columns` tolerating case/whitespace differences."""
    normalized = {c.strip().lower(): c for c in columns}
    key = expected.strip().lower()
    if key in normalized:
        return normalized[key]
    raise KeyError(
        f"Column matching {expected!r} not found. Available columns: {columns}"
    )
