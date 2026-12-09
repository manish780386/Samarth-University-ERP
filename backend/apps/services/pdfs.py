from datetime import date

from reportlab.platypus import Paragraph, Spacer

from apps.core import pdf


def certificate_pdf(req):
    s = req.student
    st = pdf.styles()
    name, prog = s.user.get_full_name(), s.program.name
    texts = {
        "BONAFIDE": f"This is to certify that <b>{name}</b> (Enrollment No. <b>{s.enrollment_no}</b>) is a bonafide student of this university, "
                    f"enrolled in <b>{prog}</b>, batch {s.batch.start_year}, and is currently studying in semester {s.current_semester}.",
        "CHARACTER": f"This is to certify that <b>{name}</b> (Enrollment No. <b>{s.enrollment_no}</b>), a student of <b>{prog}</b>, "
                     f"bears a good moral character and conduct to the best of our knowledge.",
        "NOC": f"The university has no objection to <b>{name}</b> (Enrollment No. <b>{s.enrollment_no}</b>, {prog}) for the purpose stated below.",
        "MIGRATION": f"This is to certify that <b>{name}</b> (Enrollment No. <b>{s.enrollment_no}</b>) has studied {prog} at this university "
                     f"and is permitted to migrate to another institution.",
    }
    story = []
    pdf.header(story, req.get_cert_type_display().upper())
    story += [Spacer(1, 6), Paragraph(f"Certificate No.: {req.certificate_no} &nbsp;&nbsp;&nbsp; Date: {(req.issued_on or date.today()):%d %b %Y}", st["small"]), Spacer(1, 20),
              Paragraph(texts[req.cert_type], st["p"])]
    if req.purpose:
        story += [Spacer(1, 8), Paragraph(f"Purpose: {req.purpose}", st["p"])]
    story += [Spacer(1, 50), Paragraph("Registrar", st["p"]), Paragraph("This certificate is system generated and valid with the university seal.", st["small"])]
    return pdf.render(story)
