from django.conf import settings
from django.db import transaction
from django.db.models import Count, Q
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.academics.models import CourseOffering, Enrollment
from apps.core.roles import ADMIN, EXAM_CELL, FACULTY, HOD, STUDENT
from apps.core.utils import student_of
from apps.core.viewsets import BaseViewSet, ensure_faculty_owns
from apps.notifications.services import notify

from .models import AttendanceRecord, AttendanceSession

VALID = {"P", "A", "L", "OD"}


def stats(records):
    """Per (student, offering) totals. Leave (L) is excluded from the denominator."""
    rows = records.values("student", "student__enrollment_no", "student__user__first_name", "student__user__last_name",
                          "session__offering", "session__offering__subject__code", "session__offering__subject__name").annotate(
        total=Count("id", filter=~Q(status="L")), attended=Count("id", filter=Q(status__in=["P", "OD"])))
    out = []
    for r in rows:
        pct = round(r["attended"] * 100 / r["total"], 1) if r["total"] else 100.0
        out.append({"student": r["student"], "enrollment_no": r["student__enrollment_no"],
                    "name": f'{r["student__user__first_name"]} {r["student__user__last_name"]}'.strip(),
                    "offering": r["session__offering"], "subject_code": r["session__offering__subject__code"],
                    "subject": r["session__offering__subject__name"], "total": r["total"], "attended": r["attended"],
                    "percent": pct, "shortage": pct < settings.ATTENDANCE_MIN_PERCENT})
    return out


class AttendanceSessionViewSet(BaseViewSet):
    queryset = AttendanceSession.objects.all()
    read_roles = [FACULTY, HOD, EXAM_CELL]
    write_roles = [HOD]
    faculty_path = "offering__faculty"
    dept_path = "offering__subject__department"
    select = ("offering__subject", "offering__section__batch__program")
    action_roles = {"sheet": [FACULTY, HOD], "mark": [FACULTY, HOD], "summary": [FACULTY, HOD, EXAM_CELL],
                    "shortage": [FACULTY, HOD, EXAM_CELL], "notify_shortage": [FACULTY, HOD], "my_summary": [STUDENT]}

    def _offering(self, request, pk):
        off = CourseOffering.objects.select_related("subject", "section__batch__program").filter(pk=pk).first()
        if not off:
            raise ValidationError({"offering": "Offering not found."})
        ensure_faculty_owns(request.user, off)
        return off

    @action(detail=False, methods=["get"])
    def sheet(self, request):
        """Roll-call sheet: enrolled students with any status already saved for date+period."""
        off = self._offering(request, request.query_params.get("offering"))
        date, period = request.query_params.get("date"), int(request.query_params.get("period", 1))
        existing = {}
        sess = AttendanceSession.objects.filter(offering=off, date=date, period=period).first()
        if sess:
            existing = dict(sess.records.values_list("student_id", "status"))
        studs = Enrollment.objects.filter(offering=off).select_related("student__user").order_by("student__enrollment_no")
        return Response({"offering": off.id, "date": date, "period": period, "topic": sess.topic if sess else "",
                         "students": [{"id": e.student_id, "enrollment_no": e.student.enrollment_no, "name": e.student.user.get_full_name(),
                                       "status": existing.get(e.student_id, "P")} for e in studs]})

    @action(detail=False, methods=["post"])
    @transaction.atomic
    def mark(self, request):
        """{offering, date, period, topic, records:[{student, status}]} - creates or updates the session."""
        d = request.data
        off = self._offering(request, d.get("offering"))
        if not d.get("date"):
            raise ValidationError({"date": "Date is required."})
        enrolled = set(Enrollment.objects.filter(offering=off).values_list("student_id", flat=True))
        sess, _ = AttendanceSession.objects.get_or_create(offering=off, date=d["date"], period=int(d.get("period", 1)),
                                                          defaults={"marked_by": request.user})
        sess.topic, sess.marked_by = d.get("topic", ""), request.user
        sess.save()
        n = 0
        for r in d.get("records", []):
            if r.get("status") not in VALID or r.get("student") not in enrolled:
                raise ValidationError(f"Invalid record: {r}")
            AttendanceRecord.objects.update_or_create(session=sess, student_id=r["student"], defaults={"status": r["status"]})
            n += 1
        return Response({"session": sess.id, "records": n})

    @action(detail=False, methods=["get"])
    def summary(self, request):
        off = self._offering(request, request.query_params.get("offering"))
        return Response(stats(AttendanceRecord.objects.filter(session__offering=off)))

    @action(detail=False, methods=["get"])
    def shortage(self, request):
        recs = AttendanceRecord.objects.filter(session__in=self.get_queryset())
        sem = request.query_params.get("semester")
        if sem:
            recs = recs.filter(session__offering__semester=sem)
        return Response([r for r in stats(recs) if r["shortage"]])

    @action(detail=False, methods=["post"])
    def notify_shortage(self, request):
        off = self._offering(request, request.data.get("offering"))
        low = [r for r in stats(AttendanceRecord.objects.filter(session__offering=off)) if r["shortage"]]
        from apps.people.models import StudentProfile

        users = [s.user for s in StudentProfile.objects.filter(id__in=[r["student"] for r in low]).select_related("user")]
        notify(users, f"Low attendance in {off.subject.name}", f"Your attendance is below {settings.ATTENDANCE_MIN_PERCENT}%.", "/attendance", "ATTENDANCE")
        return Response({"notified": len(users)})

    @action(detail=False, methods=["get"])
    def my_summary(self, request):
        sp = student_of(request.user)
        if not sp:
            return Response([])
        return Response(stats(AttendanceRecord.objects.filter(student=sp)))
