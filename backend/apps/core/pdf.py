from io import BytesIO

from django.conf import settings
from django.http import HttpResponse
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import HRFlowable, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

INK = colors.HexColor("#12303A")


def styles():
    s = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("t", parent=s["Title"], fontName="Helvetica-Bold", fontSize=18, textColor=INK, spaceAfter=2),
        "sub": ParagraphStyle("s", parent=s["Normal"], alignment=1, fontSize=9, textColor=colors.grey),
        "h": ParagraphStyle("h", parent=s["Heading2"], fontName="Helvetica-Bold", textColor=INK, spaceBefore=10),
        "p": ParagraphStyle("p", parent=s["Normal"], fontSize=10.5, leading=16),
        "small": ParagraphStyle("sm", parent=s["Normal"], fontSize=8.5, textColor=colors.grey),
    }


def header(story, doc_title=None):
    st, uni = styles(), settings.UNIVERSITY
    story.append(Paragraph(uni["NAME"], st["title"]))
    story.append(Paragraph(uni["ADDRESS"], st["sub"]))
    story.append(Paragraph(f"{uni['EMAIL']}  |  {uni['PHONE']}", st["sub"]))
    story.append(Spacer(1, 6))
    story.append(HRFlowable(width="100%", thickness=1.2, color=INK))
    if doc_title:
        story.append(Spacer(1, 8))
        story.append(Paragraph(doc_title, ParagraphStyle("c", parent=st["h"], alignment=1, fontSize=14)))


def table(data, widths=None, align_right_from=None):
    t = Table(data, colWidths=widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), INK),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#C9D1D6")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F3F6F8")]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if align_right_from is not None:
        style.append(("ALIGN", (align_right_from, 0), (-1, -1), "RIGHT"))
    t.setStyle(TableStyle(style))
    return t


def render(story):
    buf = BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=16 * mm, bottomMargin=16 * mm)
    doc.build(story)
    return buf.getvalue()


def pdf_response(content, filename):
    resp = HttpResponse(content, content_type="application/pdf")
    resp["Content-Disposition"] = f'attachment; filename="{filename}"'
    return resp
