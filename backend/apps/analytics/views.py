from datetime import timedelta

from django.conf import settings
from django.db.models import Avg, Count, DecimalField, Q, Sum, Value
from django.db.models.functions import Coalesce, TruncMonth
from django.utils import timezone
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.academics.models import CourseOffering, Department, Program
from apps.attendance.models import AttendanceRecord
from apps.attendance.views import stats
from apps.core.roles import ACCOUNTS, ADMIN, EXAM_CELL, FACULTY, HOD, LIBRARIAN, PLACEMENT, STUDENT, WARDEN
from apps.core.utils import student_of
from apps.exams.models import SemesterResult
from apps.exams.services import cgpa_for
from apps.fees.models import FeeInvoice, Payment
from apps.leave.models import LeaveRequest
from apps.library.models import BookIssue
from apps.lms.models import Assignment, Submission
from apps.notices.models import Notice
from apps.people.models import FacultyProfile, StudentProfile
from apps.placement.models import JobApplication, JobPosting
from apps.services.models import Grievance
from apps.timetable.models import TimetableEntry


def _money(v):
    return float(v or 0)


def institution(dept_id=None):
    sp = StudentProfile.objects.filter(status="ACTIVE")
    fp = FacultyProfile.objects.all()
    inv = FeeInvoice.objects.all()
    pay = Payment.objects.all()
    att = AttendanceRecord.objects.all()
    if dept_id:
        sp = sp.filter(program__department_id=dept_id)
        fp = fp.filter(department_id=dept_id)
        inv = inv.filter(student__program__department_id=dept_id)
        pay = pay.filter(invoice__student__program__department_id=dept_id)
        att = att.filter(student__program__department_id=dept_id)
    billed = _money(inv.exclude(status="WAIVED").aggregate(s=Sum("amount") - Sum("discount"))["s"])
    collected = _money(pay.aggregate(s=Sum("amount"))["s"])
    a = att.exclude(status="L").aggregate(t=Count("id"), p=Count("id", filter=Q(status__in=["P", "OD"])))
    since = timezone.now() - timedelta(days=180)
    monthly = pay.filter(paid_on__gte=since).annotate(m=TruncMonth("paid_on")).values("m").annotate(total=Sum("amount")).order_by("m")
    return {
        "counts": {"students": sp.count(), "faculty": fp.count(), "departments": Department.objects.count(), "programs": Program.objects.count(),
                   "open_grievances": Grievance.objects.filter(status__in=["OPEN", "IN_PROGRESS"]).count(),
                   "pending_leaves": LeaveRequest.objects.filter(status="PENDING").count()},
        "fees": {"billed": billed, "collected": collected, "pending": max(billed - collected, 0)},
        "attendance_percent": round(a["p"] * 100 / a["t"], 1) if a["t"] else None,
        "students_by_program": list(sp.values("program__name").annotate(count=Count("id")).order_by("-count")),
        "fee_collection_monthly": [{"month": r["m"].strftime("%b %Y"), "total": _money(r["total"])} for r in monthly],
        "attendance_by_department": [
            {"department": d.code, "percent": round(x["p"] * 100 / x["t"], 1) if x["t"] else 0}
            for d in Department.objects.all()
            for x in [AttendanceRecord.objects.filter(student__program__department=d).exclude(status="L").aggregate(t=Count("id"), p=Count("id", filter=Q(status__in=["P", "OD"])))]
        ],
        "placement": {"openings": JobPosting.objects.filter(is_open=True).count(), "applications": JobApplication.objects.count(),
                      "selected": JobApplication.objects.filter(status="SELECTED").count()},
        "library": {"issued": BookIssue.objects.filter(status="ISSUED").count(), "overdue": BookIssue.objects.filter(status="ISSUED", due_on__lt=timezone.localdate()).count()},
    }


class DashboardView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        u, today = request.user, timezone.localdate()
        out = {"role": u.role}
        if u.role == ADMIN or u.is_superuser:
            out["institution"] = institution()
        elif u.role == HOD:
            out["institution"] = institution(u.department_id)
        elif u.role == FACULTY:
            offs = CourseOffering.objects.filter(faculty=u, semester__is_current=True)
            todays = TimetableEntry.objects.filter(offering__in=offs, day=today.weekday()).select_related("offering__subject", "offering__section__batch__program", "room")
            out["faculty"] = {
                "courses": offs.count(),
                "today": [{"time": f"{e.start_time:%H:%M}-{e.end_time:%H:%M}", "subject": e.offering.subject.name, "section": str(e.offering.section), "room": e.room.name if e.room else ""} for e in todays],
                "to_grade": Submission.objects.filter(assignment__offering__in=offs, marks__isnull=True).count(),
                "low_attendance": len([r for r in stats(AttendanceRecord.objects.filter(session__offering__in=offs)) if r["shortage"]]),
                "pending_leaves": LeaveRequest.objects.filter(status="PENDING", applicant__department_id=u.department_id, applicant__role=STUDENT).count(),
            }
        elif u.role == STUDENT:
            sp = student_of(u)
            if sp:
                inv = FeeInvoice.objects.filter(student=sp).annotate(_paid=Coalesce(Sum("payments__amount"), Value(0), output_field=DecimalField()))
                att = stats(AttendanceRecord.objects.filter(student=sp))
                tt = TimetableEntry.objects.filter(offering__enrollments__student=sp, offering__semester__is_current=True, day=today.weekday()).select_related("offering__subject", "room").order_by("start_time")
                last = SemesterResult.objects.filter(student=sp, is_published=True).order_by("-semester__number").first()
                out["student"] = {
                    "enrollment_no": sp.enrollment_no, "semester": sp.current_semester, "cgpa": cgpa_for(sp, published_only=True),
                    "last_sgpa": float(last.sgpa) if last else None,
                    "attendance_overall": round(sum(r["attended"] for r in att) * 100 / max(sum(r["total"] for r in att), 1), 1) if att else None,
                    "attendance_shortage": [r["subject"] for r in att if r["shortage"]],
                    "fees_due": _money(sum(i.balance for i in inv)),
                    "today": [{"time": f"{e.start_time:%H:%M}-{e.end_time:%H:%M}", "subject": e.offering.subject.name, "room": e.room.name if e.room else ""} for e in tt],
                    "assignments_due": list(Assignment.objects.filter(offering__enrollments__student=sp, due_at__gte=timezone.now()).exclude(submissions__student=sp).order_by("due_at").values("id", "title", "due_at")[:5]),
                }
        elif u.role == ACCOUNTS:
            out["institution"] = {"fees": institution()["fees"], "fee_collection_monthly": institution()["fee_collection_monthly"]}
        elif u.role == EXAM_CELL:
            out["exam"] = {"results_unpublished": SemesterResult.objects.filter(is_published=False).count(), "results_published": SemesterResult.objects.filter(is_published=True).count()}
        elif u.role == LIBRARIAN:
            out["library"] = institution()["library"]
        elif u.role == PLACEMENT:
            out["placement"] = institution()["placement"]
        elif u.role == WARDEN:
            from apps.campus.models import HostelAllocation, HostelRoom

            out["hostel"] = {"rooms": HostelRoom.objects.count(), "residents": HostelAllocation.objects.filter(status="ACTIVE").count()}
        out["notices"] = list(Notice.objects.filter(pk__in=[]).values())  # populated by the client via /notices/
        out["min_attendance"] = settings.ATTENDANCE_MIN_PERCENT
        return Response(out)
