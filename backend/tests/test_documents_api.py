import io

import docx
import pytest

from app.api import documents as documents_module
from app.models import Classification, RiskLabel, ShapExplanation
from app.services.explain import ClauseExplanation, TokenAttribution


def _make_docx_bytes(paragraphs: list[str]) -> bytes:
    document = docx.Document()
    for p in paragraphs:
        document.add_paragraph(p)
    buf = io.BytesIO()
    document.save(buf)
    return buf.getvalue()


TWO_CLAUSE_DOCX = _make_docx_bytes(
    [
        "1. Termination. Either party may terminate this Agreement immediately without prior notice.",
        "2. Audit Rights. Company shall have the right to inspect Licensee records upon reasonable notice.",
    ]
)


def _fake_explain_clause(text: str) -> ClauseExplanation:
    """Mirrors the real explain_clause's shape without the real model/SHAP cost -- this test
    suite verifies the API's own wiring (persistence, idempotency, serialization), not the ML
    model's accuracy, which is already covered by docs/evaluation.md's real eval artifacts."""
    tokens = [TokenAttribution(token=t, shap_value=0.1 * i) for i, t in enumerate(text.split()[:3])]
    if "terminate" in text.lower():
        return ClauseExplanation(
            clause_type="Termination",
            confidence=0.97,
            risk_level="high",
            risk_reason="Termination right exists with explicit 'without notice' language.",
            tokens=tokens,
        )
    return ClauseExplanation(
        clause_type="Audit Rights",
        confidence=0.95,
        risk_level="medium",
        risk_reason="No bespoke risk rule exists for this category -- flagged generically for manual review.",
        tokens=tokens,
    )


@pytest.fixture(autouse=True)
def mock_ml_and_llm(monkeypatch):
    monkeypatch.setattr(documents_module, "explain_clause", _fake_explain_clause)
    monkeypatch.setattr(documents_module, "generate_recommendation", lambda *a, **k: "Review this clause.")


def _upload(client, content: bytes = TWO_CLAUSE_DOCX, filename: str = "test.docx"):
    return client.post(
        "/documents/upload",
        files={"file": (filename, content, "application/vnd.openxmlformats-officedocument.wordprocessingml.document")},
    )


class TestUpload:
    def test_upload_success(self, client):
        resp = _upload(client)
        assert resp.status_code == 200
        body = resp.json()
        assert body["clause_count"] == 2
        assert body["status"] == "parsed"

    def test_upload_unsupported_file_type(self, client):
        resp = client.post("/documents/upload", files={"file": ("test.txt", b"hello", "text/plain")})
        assert resp.status_code == 400
        assert "Unsupported file type" in resp.json()["detail"]


class TestNotFound:
    def test_clauses_nonexistent_document(self, client):
        assert client.get("/documents/999999/clauses").status_code == 404

    def test_classify_nonexistent_document(self, client):
        assert client.post("/documents/999999/classify").status_code == 404

    def test_compare_nonexistent_document(self, client):
        assert client.get("/documents/999999/compare/999998").status_code == 404

    def test_report_nonexistent_document(self, client):
        assert client.get("/documents/999999/report").status_code == 404


class TestClassify:
    def test_classify_success(self, client):
        doc_id = _upload(client).json()["document_id"]
        resp = client.post(f"/documents/{doc_id}/classify")
        assert resp.status_code == 200
        results = resp.json()["results"]
        assert len(results) == 2
        assert {r["clause_type"] for r in results} == {"Termination", "Audit Rights"}
        termination = next(r for r in results if r["clause_type"] == "Termination")
        assert termination["risk_level"] == "high"

    def test_classify_populates_rationale_and_recommendation(self, client):
        doc_id = _upload(client).json()["document_id"]
        client.post(f"/documents/{doc_id}/classify")
        clauses = client.get(f"/documents/{doc_id}/clauses").json()["clauses"]
        termination = next(c for c in clauses if c["classification"]["clause_type"] == "Termination")
        assert "without notice" in termination["risk_rationale"].lower()
        assert termination["risk_recommendation"] == "Review this clause."

    def test_classify_is_idempotent(self, client, db_session):
        doc_id = _upload(client).json()["document_id"]
        client.post(f"/documents/{doc_id}/classify")
        client.post(f"/documents/{doc_id}/classify")

        clause_ids = [c["id"] for c in client.get(f"/documents/{doc_id}/clauses").json()["clauses"]]
        classification_count = (
            db_session.query(Classification).filter(Classification.clause_id.in_(clause_ids)).count()
        )
        risk_label_count = db_session.query(RiskLabel).filter(RiskLabel.clause_id.in_(clause_ids)).count()
        assert classification_count == 2
        assert risk_label_count == 2

    def test_reclassify_replaces_shap_tokens_not_duplicates(self, client, db_session):
        doc_id = _upload(client).json()["document_id"]
        client.post(f"/documents/{doc_id}/classify")
        client.post(f"/documents/{doc_id}/classify")

        classification_ids = [c.id for c in db_session.query(Classification).all()]
        shap_count = (
            db_session.query(ShapExplanation)
            .filter(ShapExplanation.classification_id.in_(classification_ids))
            .count()
        )
        # 2 clauses x 3 tokens each (per _fake_explain_clause) = 6, not 12.
        assert shap_count == 6


class TestCompareAndReport:
    def test_compare_requires_both_classified(self, client):
        doc_a = _upload(client).json()["document_id"]
        doc_b = _upload(client).json()["document_id"]
        resp = client.get(f"/documents/{doc_a}/compare/{doc_b}")
        assert resp.status_code == 400

    def test_compare_success(self, client):
        doc_a = _upload(client).json()["document_id"]
        doc_b = _upload(client).json()["document_id"]
        client.post(f"/documents/{doc_a}/classify")
        client.post(f"/documents/{doc_b}/classify")

        resp = client.get(f"/documents/{doc_a}/compare/{doc_b}")
        assert resp.status_code == 200
        comparison = resp.json()["comparison"]
        types = {c["clause_type"] for c in comparison}
        assert types == {"Termination", "Audit Rights"}
        assert all(c["status"] == "both" for c in comparison)

    def test_report_returns_pdf(self, client):
        doc_id = _upload(client).json()["document_id"]
        client.post(f"/documents/{doc_id}/classify")
        resp = client.get(f"/documents/{doc_id}/report")
        assert resp.status_code == 200
        assert resp.headers["content-type"] == "application/pdf"
        assert len(resp.content) > 500


class TestListDocuments:
    def test_list_documents_includes_clause_count(self, client):
        doc_id = _upload(client).json()["document_id"]
        resp = client.get("/documents")
        assert resp.status_code == 200
        docs = resp.json()
        match = next(d for d in docs if d["id"] == doc_id)
        assert match["clause_count"] == 2
        assert match["status"] == "parsed"
