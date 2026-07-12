import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from ..db import get_db
from ..models import Classification, Clause, ClauseType, Document, RiskLabel, ShapExplanation
from ..models.classification import RiskLevel
from ..models.document import DocumentStatus
from ..seed import seed_dev_user
from ..services.clause_splitter import split_clauses
from ..services.comparison import compare_documents
from ..services.document_summary import generate_document_summary
from ..services.explain import explain_clause
from ..services.parsing import extract_text
from ..services.pdf_report import build_report_pdf
from ..services.recommendation import generate_recommendation

router = APIRouter(prefix="/documents", tags=["documents"])

STORAGE_DIR = Path(__file__).resolve().parents[2] / "storage" / "uploads"
ALLOWED_FORMATS = {"pdf", "docx"}
MAX_UPLOAD_SIZE = 20 * 1024 * 1024  # 20MB -- generous for a contract, even a scanned one


@router.get("")
def list_documents(db: Session = Depends(get_db)):
    documents = db.query(Document).order_by(Document.uploaded_at.desc()).all()
    return [
        {
            "id": d.id,
            "filename": d.filename,
            "status": d.status,
            "uploaded_at": d.uploaded_at,
            "clause_count": db.query(Clause).filter_by(document_id=d.id).count(),
        }
        for d in documents
    ]


@router.post("/upload")
async def upload_document(file: UploadFile, db: Session = Depends(get_db)):
    original_format = (file.filename or "").rsplit(".", 1)[-1].lower()
    if original_format not in ALLOWED_FORMATS:
        raise HTTPException(400, f"Unsupported file type: {original_format}")

    data = await file.read()
    if len(data) > MAX_UPLOAD_SIZE:
        raise HTTPException(
            400,
            f"File too large: {len(data) / (1024 * 1024):.1f}MB "
            f"(max {MAX_UPLOAD_SIZE // (1024 * 1024)}MB)",
        )

    STORAGE_DIR.mkdir(parents=True, exist_ok=True)
    stored_name = f"{uuid.uuid4()}_{file.filename}"
    stored_path = STORAGE_DIR / stored_name
    stored_path.write_bytes(data)

    owner_id = seed_dev_user(db)
    document = Document(
        owner_id=owner_id,
        filename=file.filename,
        original_format=original_format,
        status=DocumentStatus.parsing,
    )
    db.add(document)
    db.commit()
    db.refresh(document)

    try:
        text = extract_text(str(stored_path), original_format)
        split = split_clauses(text)
        for index, clause in enumerate(split):
            db.add(
                Clause(
                    document_id=document.id,
                    order_index=index,
                    text=clause.text,
                    start_offset=clause.start_offset,
                    end_offset=clause.end_offset,
                )
            )
        document.status = DocumentStatus.parsed
        db.commit()
    except Exception:
        document.status = DocumentStatus.failed
        db.commit()
        raise

    return {"document_id": document.id, "clause_count": len(split), "status": document.status}


@router.get("/{document_id}/clauses")
def list_clauses(document_id: int, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(404, "Document not found")

    clauses = (
        db.query(Clause)
        .filter_by(document_id=document_id)
        .order_by(Clause.order_index)
        .all()
    )
    return {
        "document_id": document_id,
        "status": document.status,
        "summary": document.summary,
        "clauses": [_serialize_clause(c) for c in clauses],
    }


def _serialize_clause(clause: Clause) -> dict:
    classification = clause.classification
    return {
        "id": clause.id,
        "order_index": clause.order_index,
        "text": clause.text,
        "start_offset": clause.start_offset,
        "end_offset": clause.end_offset,
        "classification": (
            {
                "clause_type": classification.clause_type.name,
                "confidence": classification.confidence,
            }
            if classification is not None
            else None
        ),
        "risk_level": clause.risk_label.risk_level if clause.risk_label is not None else None,
        "risk_rationale": clause.risk_label.rationale if clause.risk_label is not None else None,
        "risk_recommendation": clause.risk_label.recommendation if clause.risk_label is not None else None,
        "shap": (
            [{"token": t.token, "shap_value": t.shap_value} for t in classification.shap_tokens]
            if classification is not None
            else None
        ),
    }


def _get_or_create_clause_type(db: Session, name: str) -> ClauseType:
    clause_type = db.query(ClauseType).filter_by(name=name).first()
    if clause_type is None:
        clause_type = ClauseType(name=name)
        db.add(clause_type)
        db.commit()
        db.refresh(clause_type)
    return clause_type


@router.post("/{document_id}/classify")
def classify_document(document_id: int, db: Session = Depends(get_db)):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(404, "Document not found")

    clauses = (
        db.query(Clause)
        .filter_by(document_id=document_id)
        .order_by(Clause.order_index)
        .all()
    )

    results = []
    summary_input = []
    for clause in clauses:
        # Idempotent: wipe any prior classification/risk/shap for this clause before recreating.
        existing = db.query(Classification).filter_by(clause_id=clause.id).first()
        if existing is not None:
            db.query(ShapExplanation).filter_by(classification_id=existing.id).delete()
            db.query(RiskLabel).filter_by(clause_id=clause.id).delete()
            db.delete(existing)
            db.commit()

        explanation = explain_clause(clause.text)
        clause_type = _get_or_create_clause_type(db, explanation.clause_type)

        classification = Classification(
            clause_id=clause.id,
            clause_type_id=clause_type.id,
            confidence=explanation.confidence,
            model_version="distilbert-clause-type",
        )
        db.add(classification)
        db.commit()
        db.refresh(classification)

        for index, tok in enumerate(explanation.tokens):
            db.add(
                ShapExplanation(
                    classification_id=classification.id,
                    token=tok.token,
                    token_index=index,
                    shap_value=tok.shap_value,
                )
            )

        if explanation.risk_level is not None:
            recommendation = generate_recommendation(
                explanation.clause_type, explanation.risk_level, explanation.risk_reason, clause.text
            )
            db.add(
                RiskLabel(
                    clause_id=clause.id,
                    risk_level=RiskLevel(explanation.risk_level),
                    rule_derived=True,
                    human_verified=False,
                    rationale=explanation.risk_reason,
                    recommendation=recommendation,
                )
            )

        db.commit()

        results.append(
            {
                "clause_id": clause.id,
                "clause_type": explanation.clause_type,
                "confidence": explanation.confidence,
                "risk_level": explanation.risk_level,
            }
        )
        summary_input.append(
            {
                "clause_type": explanation.clause_type,
                "risk_level": explanation.risk_level,
                "risk_rationale": explanation.risk_reason,
            }
        )

    document.summary = generate_document_summary(summary_input)
    db.commit()

    return {
        "document_id": document_id,
        "clause_count": len(results),
        "results": results,
        "summary": document.summary,
    }


def _classified_clause_data(db: Session, document_id: int) -> list[dict]:
    """Clauses with a classification, as plain dicts (clause_type, risk_level, confidence, text)."""
    rows = (
        db.query(Clause, Classification, ClauseType, RiskLabel)
        .join(Classification, Classification.clause_id == Clause.id)
        .join(ClauseType, ClauseType.id == Classification.clause_type_id)
        .outerjoin(RiskLabel, RiskLabel.clause_id == Clause.id)
        .filter(Clause.document_id == document_id)
        .all()
    )
    return [
        {
            "clause_type": clause_type.name,
            "risk_level": risk_label.risk_level if risk_label is not None else None,
            "risk_rationale": risk_label.rationale if risk_label is not None else None,
            "risk_recommendation": risk_label.recommendation if risk_label is not None else None,
            "confidence": classification.confidence,
            "text": clause.text,
        }
        for clause, classification, clause_type, risk_label in rows
    ]


def _require_classified(db: Session, document_id: int) -> tuple[Document, list[dict]]:
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(404, "Document not found")
    clauses = _classified_clause_data(db, document_id)
    if not clauses:
        raise HTTPException(400, f"Document {document_id} has not been classified yet")
    return document, clauses


@router.get("/{document_id}/compare/{other_id}")
def compare(document_id: int, other_id: int, db: Session = Depends(get_db)):
    document_a, clauses_a = _require_classified(db, document_id)
    document_b, clauses_b = _require_classified(db, other_id)

    comparison = compare_documents(clauses_a, clauses_b)
    return {
        "document_a": {"id": document_a.id, "filename": document_a.filename},
        "document_b": {"id": document_b.id, "filename": document_b.filename},
        "comparison": [
            {
                "clause_type": c.clause_type,
                "risk_a": c.risk_a,
                "risk_b": c.risk_b,
                "status": c.status,
                "risk_changed": c.risk_changed,
            }
            for c in comparison
        ],
    }


@router.get("/{document_id}/report")
def report(document_id: int, db: Session = Depends(get_db)):
    document, clauses = _require_classified(db, document_id)
    pdf_bytes = build_report_pdf(document.filename, clauses)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{document.filename}_report.pdf"'},
    )
