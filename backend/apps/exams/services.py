from decimal import Decimal

from django.db.models import Q

from apps.academics.models import Enrollment

from .models import GradeScale, Mark, SemesterResult, SubjectResult

DEFAULT_SCALE = [(90, "O", 10), (80, "A+", 9), (70, "A", 8), (60, "B+", 7), (50, "B", 6), (45, "C", 5), (40, "P", 4), (0, "F", 0)]
PASS_PERCENT = 40


def grade_scale():
    rows = [(float(a), b, float(c)) for a, b, c in GradeScale.objects.order_by("-min_percent").values_list("min_percent", "grade", "points")]
    return rows or DEFAULT_SCALE


def grade_for(percent):
    for mn, g, p in grade_scale():
        if percent >= mn:
            return g, p
    return "F", 0.0


def _scale(raw, mx, target):
    return (raw / mx * target) if mx else 0.0


def finalize(sr, internal, external):
    """Fill grade fields of a SubjectResult from internal and external marks."""
    sub = sr.subject
    max_total = sub.max_internal + sub.max_external
    total = internal + external
    percent = total / max_total * 100 if max_total else 0
    ext_ok = external >= 0.4 * sub.max_external if sub.max_external else True
    passed = percent >= PASS_PERCENT and ext_ok
    grade, points = grade_for(percent) if passed else ("F", 0.0)
    sr.internal_marks, sr.external_marks = round(internal, 2), round(external, 2)
    sr.total_marks, sr.max_total, sr.percent = round(total, 2), max_total, round(percent, 2)
    sr.grade, sr.grade_points, sr.credits, sr.passed = grade, Decimal(str(points)), sub.credits, passed
    return sr


def cgpa_for(student, published_only=False):
    qs = SubjectResult.objects.filter(student=student)
    if published_only:
        qs = qs.filter(is_published=True)
    best = {}
    for r in qs:  # best attempt per subject (supports back-paper clearance)
        if r.subject_id not in best or r.grade_points > best[r.subject_id].grade_points:
            best[r.subject_id] = r
    credits = sum(r.credits for r in best.values())
    return round(float(sum(r.credits * r.grade_points for r in best.values())) / credits, 2) if credits else 0.0


def update_semester_result(student, semester):
    srs = list(SubjectResult.objects.filter(student=student, semester=semester))
    credits = sum(r.credits for r in srs)
    sgpa = round(float(sum(r.credits * r.grade_points for r in srs)) / credits, 2) if credits else 0.0
    SemesterResult.objects.update_or_create(
        student=student, semester=semester,
        defaults={"sgpa": sgpa, "cgpa": cgpa_for(student), "credits_total": credits,
                  "credits_earned": sum(r.credits for r in srs if r.passed), "backlogs": sum(1 for r in srs if not r.passed)})


def compute_semester(semester):
    """(Re)compute subject results + SGPA/CGPA for every enrolled student of a semester."""
    from apps.academics.models import CourseOffering

    students = set()
    for off in CourseOffering.objects.filter(semester=semester).select_related("subject"):
        sub = off.subject
        for en in Enrollment.objects.filter(offering=off).select_related("student"):
            i_raw = i_max = e_raw = e_max = 0.0
            marks = Mark.objects.filter(student=en.student, schedule__offering=off).select_related("schedule__exam")
            for m in marks:
                got = 0.0 if m.is_absent else float(m.marks_obtained)
                mx = float(m.schedule.max_marks)
                t = m.schedule.exam.exam_type
                external = t in ("ENDSEM", "SUPPLEMENTARY") or (t == "PRACTICAL" and sub.subject_type == "LAB")
                if external:
                    e_raw, e_max = e_raw + got, e_max + mx
                else:
                    i_raw, i_max = i_raw + got, i_max + mx
            if not marks:
                continue
            sr, _ = SubjectResult.objects.get_or_create(student=en.student, offering=off, defaults={"subject": sub, "semester": semester})
            finalize(sr, _scale(i_raw, i_max, sub.max_internal), _scale(e_raw, e_max, sub.max_external))
            sr.save()
            students.add(en.student)
    for s in students:
        update_semester_result(s, semester)
    return len(students)
