from decimal import Decimal, InvalidOperation

from django.db import transaction
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.academics.models import Enrollment
from apps.core import pdf
from apps.core.roles import ADMIN, ANY, EXAM_CELL, FACULTY, HOD, STUDENT
from apps.core.utils import student_of
from apps.core.viewsets import BaseViewSet, ensure_faculty_owns
from apps.notifications.services import notify

from . import services
from .models import Exam, ExamSchedule, GradeScale, Mark, RevaluationRequest, SemesterResult, SubjectResult
from .pdfs import marksheet_pdf


class GradeScaleViewSet(BaseViewSet):
    queryset = GradeScale.objects.all()
    write_roles = [ADMIN, EXAM_CELL]
    ordering = ("-min_percent",)


class ExamViewSet(BaseViewSet):
    queryset = Exam.objects.all()
    write_roles = [ADMIN, EXAM_CELL]
    select = ("semester__batch__program",)


class ExamScheduleViewSet(BaseViewSet):
    queryset = ExamSchedule.objects.all()
    write_roles = [ADMIN, EXAM_CELL]
    dept_path = "offering__subject__department"
    ordering = ("date", "start_time")
    select = ("exam__semester", "offering__subject", "offering__section__batch__program")
    action_roles = {"sheet": [FACULTY, HOD, EXAM_CELL], "enter_marks": [FACULTY, HOD, EXAM_CELL], "lock": [EXAM_CELL]}

    def scope_queryset(self, qs):
        u = self.request.user
        if u.role == STUDENT:
            sp = student_of(u)
            return qs.filter(offering__enrollments__student=sp) if sp else qs.none()
        return super().scope_queryset(qs)

    @action(detail=True, methods=["get"])
    def sheet(self, request, pk=None):
        sch = ExamSchedule.objects.select_related("offering__subject").get(pk=self.get_object().pk)
        ensure_faculty_owns(request.user, sch.offering)
        existing = {m.student_id: m for m in sch.marks.all()}
        rows = Enrollment.objects.filter(offering=sch.offering).select_related("student__user").order_by("student__enrollment_no")
        return Response({"max_marks": sch.max_marks, "locked": sch.is_locked, "students": [
            {"id": e.student_id, "enrollment_no": e.student.enrollment_no, "name": e.student.user.get_full_name(),
             "marks_obtained": existing[e.student_id].marks_obtained if e.student_id in existing else "",
             "is_absent": existing[e.student_id].is_absent if e.student_id in existing else False} for e in rows]})

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def enter_marks(self, request, pk=None):
        sch = self.get_object()
        ensure_faculty_owns(request.user, sch.offering)
        if sch.is_locked and request.user.role != EXAM_CELL:
            raise ValidationError("Marks are locked. Ask the exam cell to unlock.")
        enrolled = set(Enrollment.objects.filter(offering=sch.offering).values_list("student_id", flat=True))
        n = 0
        for r in request.data.get("marks", []):
            if r.get("student") not in enrolled:
                raise ValidationError(f"Student {r.get('student')} is not enrolled.")
            absent = bool(r.get("is_absent"))
            try:
                val = Decimal(str(r.get("marks_obtained") or 0))
            except InvalidOperation:
                raise ValidationError("Marks must be numbers.")
            if val < 0 or val > sch.max_marks:
                raise ValidationError(f"Marks must be between 0 and {sch.max_marks}.")
            Mark.objects.update_or_create(schedule=sch, student_id=r["student"], defaults={"marks_obtained": 0 if absent else val, "is_absent": absent, "entered_by": request.user})
            n += 1
        return Response({"saved": n})

    @action(detail=True, methods=["post"])
    def lock(self, request, pk=None):
        sch = self.get_object()
        sch.is_locked = bool(request.data.get("locked", True))
        sch.save(update_fields=["is_locked"])
        return Response({"locked": sch.is_locked})


class MarkViewSet(BaseViewSet):
    queryset = Mark.objects.all()
    read_roles = [FACULTY, HOD, EXAM_CELL, STUDENT]
    write_roles = [EXAM_CELL]
    student_path = "student"
    dept_path = "student__program__department"
    faculty_path = "schedule__offering__faculty"
    select = ("schedule__exam", "schedule__offering__subject")


class SubjectResultViewSet(BaseViewSet):
    queryset = SubjectResult.objects.all()
    read_roles = [HOD, EXAM_CELL, FACULTY, STUDENT]
    write_roles = [EXAM_CELL]
    student_path = "student"
    dept_path = "student__program__department"
    select = ("student__user", "semester__batch__program")
    action_roles = {"compute": [EXAM_CELL], "publish": [EXAM_CELL]}

    def scope_queryset(self, qs):
        qs = super().scope_queryset(qs)
        return qs.filter(is_published=True) if self.request.user.role == STUDENT else qs

    @action(detail=False, methods=["post"])
    def compute(self, request):
        sem = request.data.get("semester")
        if not sem:
            raise ValidationError({"semester": "Semester is required."})
        from apps.academics.models import Semester

        return Response({"students_processed": services.compute_semester(Semester.objects.get(pk=sem))})

    @action(detail=False, methods=["post"])
    def publish(self, request):
        sem, flag = request.data.get("semester"), bool(request.data.get("publish", True))
        SubjectResult.objects.filter(semester_id=sem).update(is_published=flag)
        srs = SemesterResult.objects.filter(semester_id=sem)
        srs.update(is_published=flag)
        if flag:
            notify([r.student.user for r in srs.select_related("student__user")], "Results published", "Your semester result is now available.", "/results", "RESULT")
        return Response({"published": flag, "students": srs.count()})


class SemesterResultViewSet(BaseViewSet):
    queryset = SemesterResult.objects.all()
    read_roles = [HOD, EXAM_CELL, FACULTY, STUDENT]
    write_roles = [EXAM_CELL]
    student_path = "student"
    dept_path = "student__program__department"
    select = ("student__user", "semester__batch__program")
    action_roles = {"marksheet": ANY, "transcript": ANY}

    def scope_queryset(self, qs):
        qs = super().scope_queryset(qs)
        return qs.filter(is_published=True) if self.request.user.role == STUDENT else qs

    @action(detail=True, methods=["get"])
    def marksheet(self, request, pk=None):
        sr = self.get_object()
        content = marksheet_pdf(sr.student, [sr], f"STATEMENT OF MARKS - SEMESTER {sr.semester.number}")
        return pdf.pdf_response(content, f"marksheet_{sr.student.enrollment_no}_sem{sr.semester.number}.pdf")

    @action(detail=False, methods=["get"])
    def transcript(self, request):
        sid = request.query_params.get("student") or (student_of(request.user).id if student_of(request.user) else None)
        rows = list(self.get_queryset().filter(student_id=sid).order_by("semester__number"))
        if not rows:
            return Response({"detail": "No published results."}, status=404)
        content = marksheet_pdf(rows[0].student, rows, "ACADEMIC TRANSCRIPT")
        return pdf.pdf_response(content, f"transcript_{rows[0].student.enrollment_no}.pdf")


class RevaluationViewSet(BaseViewSet):
    queryset = RevaluationRequest.objects.all()
    write_roles = [STUDENT, EXAM_CELL]
    student_path = "student"
    dept_path = "student__program__department"
    serializer_readonly = ("status", "new_external_marks", "remarks")
    serializer_optional = ("student",)
    select = ("subject_result__subject",)
    action_roles = {"complete": [EXAM_CELL]}

    def perform_create(self, serializer):
        sp = student_of(self.request.user)
        sr = serializer.validated_data["subject_result"]
        if sp and (sr.student_id != sp.id or not sr.is_published):
            raise ValidationError("You can only request revaluation of your own published results.")
        serializer.save(student=sr.student)

    @action(detail=True, methods=["post"])
    def complete(self, request, pk=None):
        """{new_external_marks, status?, remarks?} - updates the result and recalculates SGPA/CGPA."""
        rv = self.get_object()
        sr = rv.subject_result
        new = request.data.get("new_external_marks")
        if new not in (None, ""):
            ext = float(new)
            if ext < 0 or ext > sr.subject.max_external:
                raise ValidationError(f"External marks must be between 0 and {sr.subject.max_external}.")
            services.finalize(sr, float(sr.internal_marks), ext)
            sr.save()
            services.update_semester_result(sr.student, sr.semester)
            rv.new_external_marks = ext
        rv.status = request.data.get("status", "COMPLETED")
        rv.remarks = request.data.get("remarks", "")
        rv.save()
        notify([rv.student.user], "Revaluation update", f"Your revaluation request is {rv.status.lower()}.", "/results", "RESULT")
        return Response({"status": rv.status})
