from datetime import datetime, timezone

from fpdf import FPDF

RISK_COLORS = {
    "high": (220, 38, 38),
    "medium": (217, 119, 6),
    "low": (22, 163, 74),
    None: (107, 114, 128),
}


def build_report_pdf(filename: str, clauses: list[dict]) -> bytes:
    """clauses: [{"clause_type": str, "risk_level": str | None, "risk_rationale": str | None,
    "risk_recommendation": str | None, "confidence": float, "text": str}]"""
    counts = {"high": 0, "medium": 0, "low": 0}
    for clause in clauses:
        risk = clause["risk_level"]
        if risk in counts:
            counts[risk] += 1

    pdf = FPDF()
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Contract Clause Risk Report", new_x="LMARGIN", new_y="NEXT")

    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(80, 80, 80)
    pdf.cell(0, 6, f"Document: {filename}", new_x="LMARGIN", new_y="NEXT")
    generated_at = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    pdf.cell(0, 6, f"Generated: {generated_at}", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.set_font("Helvetica", "B", 11)
    pdf.set_text_color(0, 0, 0)
    summary = (
        f"{len(clauses)} clauses  |  {counts['high']} high risk  |  "
        f"{counts['medium']} medium  |  {counts['low']} low"
    )
    pdf.cell(0, 8, summary, new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    for clause in clauses:
        risk = clause["risk_level"]
        pdf.set_font("Helvetica", "B", 11)
        pdf.set_text_color(0, 0, 0)
        pdf.cell(0, 7, clause["clause_type"], new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "B", 9)
        pdf.set_text_color(*RISK_COLORS.get(risk, RISK_COLORS[None]))
        risk_label = risk.upper() if risk else "NOT SCORED"
        confidence_pct = round(clause["confidence"] * 100)
        pdf.cell(0, 6, f"{risk_label}  ({confidence_pct}% confidence)", new_x="LMARGIN", new_y="NEXT")

        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(40, 40, 40)
        excerpt = clause["text"][:280] + ("..." if len(clause["text"]) > 280 else "")
        pdf.multi_cell(0, 5, excerpt, new_x="LMARGIN", new_y="NEXT")

        rationale = clause.get("risk_rationale")
        if rationale:
            pdf.set_font("Helvetica", "I", 8)
            pdf.set_text_color(90, 90, 90)
            pdf.multi_cell(0, 5, f"Why: {rationale}", new_x="LMARGIN", new_y="NEXT")

        recommendation = clause.get("risk_recommendation")
        if recommendation:
            pdf.set_font("Helvetica", "I", 8)
            pdf.set_text_color(90, 90, 90)
            pdf.multi_cell(0, 5, f"Recommendation: {recommendation}", new_x="LMARGIN", new_y="NEXT")

        pdf.ln(3)

    return bytes(pdf.output())
