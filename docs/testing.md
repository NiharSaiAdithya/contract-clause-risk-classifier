# Testing — Weeks 18-19

## Running the suite

```
cd backend
pytest
```

64 tests, no setup needed beyond the normal local dev environment (a reachable `contract_risk`
Postgres database via `DATABASE_URL`). No separate test database, no fixtures to seed manually —
see "How isolation works" below for why.

## What's covered

- **`tests/test_risk_rules.py`** (30 tests) — every branch of the rule-based risk scoring
  (`score_termination`, `score_auto_renewal`, `score_governing_law`,
  `score_limitation_of_liability`, `score_generic_presence`, `score_risk_for_inference`) and the
  human-readable `reason_for_risk` companion.
- **`tests/test_comparison.py`** (9 tests) — the document-comparison logic (worst-risk-wins per
  clause type, only-in-A/only-in-B/both status, risk-changed detection).
- **`tests/test_recommendation.py`** (11 tests) — the Groq prompt-building logic and
  `generate_recommendation`'s fail-safe behavior (missing API key, the Groq client raising, a
  blank/`None` response) using a fake stand-in client — no real Groq API calls in the suite.
- **`tests/test_documents_api.py`** (14 tests) — the actual HTTP API via FastAPI's `TestClient`:
  upload success/failure, 404s on all document-scoped endpoints, classify + idempotency + no
  duplicate SHAP rows on reclassify, compare, PDF report, document listing. `explain_clause` and
  `generate_recommendation` are monkeypatched to fast canned returns here.

## What's deliberately NOT covered here

- **The ML model's classification accuracy.** That's a data-science question, not a
  unit-testable one — see [docs/evaluation.md](evaluation.md) for the real classification report,
  confusion-matrix analysis, and baseline comparisons (zero-shot LLM, legal-domain BERT), all
  computed against a real held-out validation set. Re-running the actual model on every test run
  would also make the suite slow (~20-45s/clause with SHAP) and wouldn't add confidence beyond
  what's already measured there.
- **SHAP explanation quality** — see `ml/data/eval/` for the (currently deferred) human-eval study
  design, a separate question from "does the API correctly persist and return whatever the
  explainer produces," which the API tests above do cover.
- **The frontend.** No frontend test framework is set up — this project's frontend QA has
  consistently been live browser-driven verification (upload → classify → dashboard → expand →
  compare → export, checked for real in a real browser) rather than component tests, and that
  continues to be the approach.

## How isolation works

Every test runs inside a database transaction that's rolled back afterward (`tests/conftest.py`'s
`db_session` fixture) — route handlers' internal `db.commit()` calls only commit to a savepoint,
so nothing persists once the test ends, verified by comparing real row counts before/after a full
suite run (identical both times).

Tests run directly against the real dev database (`contract_risk`) rather than a separate
`contract_risk_test` database. That wasn't the original design — a separate test database was
built first, but this particular Postgres 18 + psycopg2 install has a reproducible bug where a
second connection to a *different* database within the same process fails authentication (a
libpq/driver quirk, confirmed via the Postgres server log showing a genuine SCRAM rejection, not a
`pg_hba.conf` issue — repeated connections to the *same* database in one process work fine). Rather
than chase that further, the transactional-rollback pattern alone — which is what actually
guarantees no data persists — does the job on its own.
