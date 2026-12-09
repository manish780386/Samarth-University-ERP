from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.roles import ADMIN, ANY, FACULTY, HOD, STUDENT
from apps.core.utils import student_of
from apps.core.viewsets import BaseViewSet

from .models import AcademicYear, Batch, CourseOffering, Department, Enrollment, Program, Section, Semester, Subject


class DepartmentViewSet(BaseViewSet):
    queryset = Department.objects.all()
    search_fields = ["name", "code"]
    ordering = ("name",)


class ProgramViewSet(BaseViewSet):
    queryset = Program.objects.all()
    search_fields = ["name", "code"]
    ordering = ("name",)


class AcademicYearViewSet(BaseViewSet):
    queryset = AcademicYear.objects.all()
    ordering = ("-start_date",)


class BatchViewSet(BaseViewSet):
    queryset = Batch.objects.all()


class SemesterViewSet(BaseViewSet):
    queryset = Semester.objects.all()
    select = ("batch__program",)


class SectionViewSet(BaseViewSet):
    queryset = Section.objects.all()
    select = ("batch__program",)


class SubjectViewSet(BaseViewSet):
    queryset = Subject.objects.all()
    write_roles = [ADMIN, HOD]
    dept_write = "department"
    search_fields = ["code", "name"]
    ordering = ("code",)


class CourseOfferingViewSet(BaseViewSet):
    queryset = CourseOffering.objects.all()
    write_roles = [ADMIN, HOD]
    select = ("section__batch__program", "semester__batch__program")
    search_fields = ["subject__code", "subject__name"]
    action_roles = {"mine": ANY, "students": [ADMIN, HOD, FACULTY], "enroll_section": [ADMIN, HOD]}

    def scope_queryset(self, qs):
        u = self.request.user
        if u.role == HOD and u.department_id:
            return qs.filter(subject__department_id=u.department_id)
        return qs

    @action(detail=False, methods=["get"])
    def mine(self, request):
        u = request.user
        qs = self.get_queryset()
        sp = student_of(u)
        if u.role == STUDENT:
            qs = qs.filter(enrollments__student=sp) if sp else qs.none()
        else:
            qs = qs.filter(faculty=u)
        cur = request.query_params.get("current")
        if cur:
            qs = qs.filter(semester__is_current=True)
        return Response(self.get_serializer(qs.distinct(), many=True).data)

    @action(detail=True, methods=["get"])
    def students(self, request, pk=None):
        off = self.get_object()
        rows = Enrollment.objects.filter(offering=off).select_related("student__user").order_by("student__enrollment_no")
        return Response([{"id": e.student_id, "enrollment_no": e.student.enrollment_no, "name": e.student.user.get_full_name()} for e in rows])

    @action(detail=True, methods=["post"])
    def enroll_section(self, request, pk=None):
        from apps.people.models import StudentProfile

        off = self.get_object()
        studs = StudentProfile.objects.filter(section=off.section, status="ACTIVE")
        made = 0
        for s in studs:
            _, c = Enrollment.objects.get_or_create(student=s, offering=off)
            made += int(c)
        return Response({"enrolled": made, "total_in_section": studs.count()})


class EnrollmentViewSet(BaseViewSet):
    queryset = Enrollment.objects.all()
    write_roles = [ADMIN, HOD]
    student_path = "student"
    dept_path = "offering__subject__department"
    select = ("student__user", "offering__subject", "offering__section__batch__program")
