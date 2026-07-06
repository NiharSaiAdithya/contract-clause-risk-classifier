# Explainable Contract Clause Risk Classification System

Classifies each clause in a contract by type and risk level, and explains the decision
by highlighting the words that drove it (SHAP), using the same model that made the
classification rather than a separate after-the-fact explanation. Also generates a
short actionable recommendation per clause via an LLM.

See [docs/requirements.md](docs/requirements.md) for scope, clause types, and the DB schema, and
[docs/evaluation.md](docs/evaluation.md) for classification metrics, a zero-shot LLM baseline
comparison, and a legal-domain BERT baseline comparison.

## Structure
- `backend/` — FastAPI app: document pipeline, classifier, SHAP explainer, recommendation
  generator, API, test suite
- `frontend/` — React + Vite dashboard
- `ml/` — CUAD data prep, rule-based risk labeling, fine-tuning scripts/notebooks, evaluation
- `docs/` — requirements, schema notes, wireframes, evaluation writeup, testing guide

## Prerequisites

Whichever setup path you use below, you'll need:
- A **Groq API key** (free) from [console.groq.com](https://console.groq.com) — powers the
  per-clause recommendation feature and a few `ml/scripts/` tools. The app runs without one;
  recommendations just come back empty.
- **Model files**: the fine-tuned DistilBERT classifier at `ml/models/distilbert-clause-type/` is
  **not in git** (gitignored — the weights are ~260MB, too large for source control). Neither
  setup path below produces it automatically. Either:
  1. Ask whoever has it for a copy of the `ml/models/distilbert-clause-type/` directory, or
  2. Run `ml/notebooks/finetune_clause_classifier.ipynb` yourself in Google Colab (free GPU tier)
     with `SAMPLE_SIZE = None` — see the notebook's own first cell for details.

  Without this, `/documents/{id}/classify` will fail with a clear "no model found" error — parsing
  and upload still work fine.

## Option A: Docker Compose (recommended)

One command brings up Postgres, the backend API, and the frontend dev server together.

```
cp .env.example .env          # fill in GROQ_API_KEY (optional)
docker compose up
```

- Frontend: http://localhost:5173
- Backend: http://localhost:8000
- Alembic migrations run automatically on backend startup.
- Copy your model files into `ml/models/distilbert-clause-type/` on the host — it's mounted into
  the container, so no rebuild is needed when the model changes.
- Source code is bind-mounted for both services, so `uvicorn --reload` and Vite's dev server
  hot-reload on edits, same as running natively.
- This spins up its **own** Postgres container (a fresh, separate database from any native
  Postgres install you might already have) — no port conflict, since the container's Postgres
  isn't exposed to the host by default.

## Option B: Native local setup

### Backend
```
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env          # fill in DATABASE_URL, GROQ_API_KEY
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend
```
cd frontend
npm install
npm run dev
```

### Database
PostgreSQL 18, database name `contract_risk`. Connection string in `backend/.env` (see
`.env.example`).

### OCR (optional)
Scanned-PDF pages fall back to OCR via [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki)
(Windows installer). Without it, native-text PDFs and DOCX files still work fine.

## Testing

Backend has a pytest suite (64 tests: rule-logic unit tests + API integration tests). See
[docs/testing.md](docs/testing.md) for how to run it and what it does/doesn't cover.
