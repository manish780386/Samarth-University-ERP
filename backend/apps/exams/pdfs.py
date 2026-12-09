from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, Spacer

from apps.core import pdf

from .models import SubjectResult


def marksheet_pdf(student, sem_results, title):
    st = pdf.styles()
    story = []
    pdf.header(story, title)
    story.append(Spacer(1, 8))
    info = [["Name", student.user.get_full_name(), "Enrollment No.", student.enrollment_no],
            ["Programme", str(student.program), "Batch", str(student.batch)]]
    from reportlab.platypus import Table, TableStyle
    grid = Table(info, colWidths=[28 * mm, 62 * mm, 32 * mm, 50 * mm])
    grid.setStyle(TableStyle([("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"), ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"), ("FONTSIZE", (0, 0), (-1, -1), 9.5)]))
    story.append(grid)
    for sr in sem_results:
        story.append(Paragraph(f"Semester {sr.semester.number}", st["h"]))
        rows = [["Code", "Subject", "Cr", "Int", "Ext", "Total", "Grade", "GP"]]
        for r in SubjectResult.objects.filter(student=student, semester=sr.semester, is_published=True).select_related("subject"):
            rows.append([r.subject.code, r.subject.name[:34], r.credits, r.internal_marks, r.external_marks, f"{r.total_marks}/{r.max_total}", r.grade, r.grade_points])
        story.append(pdf.table(rows, widths=[22 * mm, 62 * mm, 10 * mm, 14 * mm, 14 * mm, 22 * mm, 14 * mm, 12 * mm], align_right_from=2))
        story.append(Spacer(1, 4))
        result = "PASS" if sr.backlogs == 0 else f"BACKLOGS: {sr.backlogs}"
        story.append(Paragraph(f"<b>SGPA:</b> {sr.sgpa} &nbsp;&nbsp; <b>CGPA:</b> {sr.cgpa} &nbsp;&nbsp; <b>Credits earned:</b> {sr.credits_earned}/{sr.credits_total} &nbsp;&nbsp; <b>Result:</b> {result}", st["p"]))
    story.append(Spacer(1, 26))
    story.append(Paragraph("Controller of Examinations", st["small"]))
    story.append(Paragraph("This is a system generated statement of marks.", st["small"]))
    return pdf.render(story)
