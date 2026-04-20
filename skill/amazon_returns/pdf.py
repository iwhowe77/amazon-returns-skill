"""Compile Phase-3 results into a single PDF the user can take to UPS."""
from pathlib import Path


def build_pdf(results: list[dict], output_path: str) -> str:
    """Build the final deliverable PDF.

    Page 1: summary table (item, status, method, refund, drop-off-by, notes)
    Subsequent pages: one per successful return with the QR code rendered large.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import inch
        from reportlab.platypus import (
            SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
            Image, PageBreak,
        )
    except ImportError as e:
        raise RuntimeError(
            "reportlab not installed. Run: uv pip install --system reportlab  "
            "OR install it into the browser-harness tool env."
        ) from e

    Path(output_path).parent.mkdir(parents=True, exist_ok=True)

    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.5 * inch, rightMargin=0.5 * inch,
        topMargin=0.5 * inch, bottomMargin=0.5 * inch,
    )
    styles = getSampleStyleSheet()
    h1 = styles["Heading1"]
    body = styles["BodyText"]
    small = ParagraphStyle("small", parent=body, fontSize=9, leading=11)

    story: list = []
    story.append(Paragraph("Amazon Returns — Drop-off Bundle", h1))
    story.append(Spacer(1, 0.1 * inch))
    story.append(Paragraph(
        f"{len(results)} item(s) processed. Take this PDF to any UPS Store; show the QR codes below.",
        body,
    ))
    story.append(Spacer(1, 0.2 * inch))

    # Summary table
    table_data = [["Item", "Status", "Method", "Refund", "Drop-off by", "Notes"]]
    for r in results:
        notes = "; ".join(r.get("notes") or []) or "-"
        if len(notes) > 60:
            notes = notes[:57] + "..."
        table_data.append([
            Paragraph((r.get("item") or "")[:60], small),
            r.get("status", "-"),
            Paragraph((r.get("return_method") or "-")[:40], small),
            r.get("refund_amount") or "-",
            r.get("drop_off_by") or "-",
            Paragraph(notes, small),
        ])
    tbl = Table(
        table_data,
        colWidths=[1.6 * inch, 0.8 * inch, 1.3 * inch, 0.8 * inch, 1.1 * inch, 2.0 * inch],
        repeatRows=1,
    )
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#232F3E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#d5dbdb")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f7f9fa")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(tbl)

    # Per-item QR pages
    for r in results:
        if not r.get("qr_path"):
            continue
        p = Path(r["qr_path"])
        if not p.exists():
            continue
        story.append(PageBreak())
        story.append(Paragraph(r.get("item") or "Return", h1))
        story.append(Spacer(1, 0.15 * inch))
        meta_bits = []
        if r.get("return_method"):   meta_bits.append(f"<b>Method:</b> {r['return_method']}")
        if r.get("refund_amount"):   meta_bits.append(f"<b>Refund:</b> {r['refund_amount']}")
        if r.get("payment_method"):  meta_bits.append(f"<b>To:</b> {r['payment_method']}")
        if r.get("drop_off_by"):     meta_bits.append(f"<b>Drop off by:</b> {r['drop_off_by']}")
        if meta_bits:
            story.append(Paragraph(" &nbsp;•&nbsp; ".join(meta_bits), body))
            story.append(Spacer(1, 0.25 * inch))
        story.append(Image(str(p), width=4 * inch, height=4 * inch, kind="proportional"))

    doc.build(story)
    return str(output_path)
