# Requirements & Scope

*Originally drafted Weeks 1-2; updated Week 20 to reflect the system as actually built through
Week 19 — see `docs/evaluation.md` for model metrics/baselines and `docs/testing.md`/`README.md`
for the test suite and Docker Compose setup added in Weeks 18-19.*

## Problem
Reviewing contracts manually is slow and requires legal expertise most people don't have.
"Chat with your contract" tools answer questions but give no reliable signal about which
specific clauses are unusual or risky, and their explanations amount to "here's the paragraph
I found" rather than "here's why this specific wording is a problem." This system classifies
each clause by type and risk level, highlights the words that drove that judgment using the
same model that made the decision, and generates an actionable recommendation for what to do
about it.

## In scope
- Upload a contract (PDF/DOCX, plain text or scanned)
- Parse and split into individual clauses
- Classify each clause by type (fixed shortlist, see below)
- Score each clause's risk level relative to standard/typical wording for that type
- Explain the decision via SHAP per-word attribution
- Generate a short actionable recommendation per clause via LLM (Groq), grounded in the
  rule-derived risk reason — added Weeks 16-17 as a paper-strengthening addition
- Dashboard: color-coded clauses, expandable explanations, summary report
- Document comparison: diff two contracts clause-by-clause
- Export a summary report (PDF)

## Explicitly out of scope
- Full legal-code compliance checking (needs a curated jurisdiction-specific legal KB)
- Multi-document knowledge graphs
- Agentic multi-step legal reasoning
- General-purpose "ask anything" chat as the primary interface

## Clause types (as of Weeks 12-13)

Started with 3 (Termination, Auto-Renewal, Governing Law) to prove the pipeline end-to-end, then
expanded to all CUAD categories with >=100 labeled examples — **25 real categories total** (see
`ml/scripts/cuad_categories.py` for the authoritative list/mapping). Note: 3 of the categories
originally planned (Indemnification, Confidentiality/NDA, Payment Terms) **do not exist in CUAD**
— confirmed against the real downloaded dataset, not just its documentation — so the expansion
uses CUAD's actual well-supported categories instead of those three.

| Clause type | Risk rule |
|---|---|
| Termination | Bespoke: no notice period (or explicit "without notice") = high; notice period mentioned = medium; right doesn't exist = low |
| Auto-Renewal | Bespoke: silent/short-notice renewal = high; >=60 days notice = low |
| Governing Law | Bespoke: no jurisdiction named = high; established commercial jurisdiction = low; else medium |
| Limitation of Liability | Bespoke: explicitly uncapped = high; cap language present = low; ambiguous = medium |
| 21 others (License Grant, Audit Rights, Anti-Assignment, Insurance, Non-Compete, etc.) | Generic placeholder: presence flagged "medium" — **known limitation**, not a nuanced judgment (no strong basis yet for bespoke criteria on most of these) |

Categories with <100 labeled examples (9 total: Most Favored Nation, No-Solicit of Customers/
Employees, Non-Disparagement, Price Restrictions, Affiliate License-Licensor, Unlimited/All-You-
Can-Eat-License, Source Code Escrow, Third Party Beneficiary) are used only as negative "Other"
training examples, not as their own class — too little data to train reliably.

## Wireframe notes — Clause Dashboard (built Weeks 10-11, expanded Weeks 16-17)
```
┌─────────────────────────────────────────────────────────┐
│ [Upload Contract]                    Doc: acme_msa.pdf   │
├─────────────────────────────────────────────────────────┤
│ Summary: 14 clauses | 2 high risk | 4 medium | 8 low     │
├─────────────────────────────────────────────────────────┤
│ ● Termination            [HIGH RISK]         ▲ expanded  │
│   "...may terminate immediately without notice..."       │
│   highlighted: immediately, without, notice              │
│   Why: Termination right exists with explicit 'without   │
│   notice' language -- no warning period before            │
│   termination.                                            │
│   Recommendation: Negotiate a minimum notice period or    │
│   cure provision before signing.                          │
│                                                            │
│ ● Auto-Renewal           [LOW RISK]          ▼ expand    │
│   "...renews annually with 60 days written notice..."    │
│                                                            │
│ ● Governing Law          [MEDIUM RISK]       ▼ expand    │
├─────────────────────────────────────────────────────────┤
│ [Export PDF Report]        [Compare with another doc]    │
└─────────────────────────────────────────────────────────┘
```
Clicking "expand" reveals the SHAP-highlighted clause text, the rule-derived reason ("Why:"), and
an LLM-generated recommendation grounded in that reason — never fabricated for categories with no
bespoke rule (those get an honest "review manually" recommendation instead of invented specifics).

## DB schema (see backend/app/models/)
`users`, `documents`, `clause_types`, `clauses`, `classifications`, `risk_labels`,
`shap_explanations`. `risk_labels` carries both `rationale` (the rule-derived "Why") and
`recommendation` (the LLM-generated suggestion) alongside `risk_level`. No vector DB / embeddings —
not needed for the core product (only relevant if RAG-QA is added later as a bonus).
