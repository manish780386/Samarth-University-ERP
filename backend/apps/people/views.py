import csv
import io
from datetime import date

from django.db import transaction
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.academics.models import Batch, Program, Section
from apps.core.roles import ADMIN, ANY, HOD, STUDENT
from apps.core.utils import student_of
from apps.core.viewsets import BaseViewSet
from apps.notifications.services import notify

from .models import AdmissionApplication, FacultyProfile, StudentDocument, StudentProfile
from .serializers import FacultySerializer, StudentSerializer


class StudentViewSet(BaseViewSet):
    queryset = StudentProfile.objects.all()
    serializer_class = StudentSerializer
    write_roles = [ADMIN, HOD]
    dept_path = "program__department"
    search_fields = ["enrollment_no", "user__first_name", "user__last_name", "user__email"]
    ordering = ("enrollment_no",)
    action_roles = {"me": ANY, "import_csv": [ADMIN, HOD]}
    parser_classes = [JSONParser, FormParser, MultiPartParser]

    def scope_queryset(self, qs):
        if self.request.user.role == STUDENT:
            return qs.filter(user=self.request.user)
        return super().scope_queryset(qs)

    @action(detail=False, methods=["get"])
    def me(self, request):
        sp = student_of(request.user)
        if not sp:
            return Response({"detail": "No student profile."}, status=404)
        return Response(self.get_serializer(sp).data)

    @action(detail=False, methods=["post"])
    def import_csv(self, request):
        """CSV columns: enrollment_no, first_name, last_name, email, program_code, batch_year, section, dob (YYYY-MM-DD), gender, guardian_name, guardian_phone"""
        f = request.FILES.get("file")
        if not f:
            raise ValidationError({"file": "Upload a CSV file."})
        reader = csv.DictReader(io.StringIO(f.read().decode("utf-8-sig")))
        created, errors = 0, []
        for i, row in enumerate(reader, start=2):
            try:
                with transaction.atomic():
                    program = Program.objects.get(code=row["program_code"].strip())
                    batch = Batch.objects.get(program=program, start_year=int(row["batch_year"]))
                    section = Section.objects.filter(batch=batch, name=(row.get("section") or "").strip()).first()
                    data = {"enrollment_no": row["enrollment_no"].strip(), "first_name": row["first_name"].strip(), "last_name": (row.get("last_name") or "").strip(),
                            "email": (row.get("email") or "").strip(), "program": program.id, "batch": batch.id, "section": section.id if section else None,
                            "gender": (row.get("gender") or "").strip()[:1].upper(), "guardian_name": (row.get("guardian_name") or "").strip(),
                            "guardian_phone": (row.get("guardian_phone") or "").strip(), "admission_date": date.today().isoformat()}
                    if row.get("dob"):
                        data["dob"] = row["dob"].strip()
                    s = StudentSerializer(data=data, context={"request": request})
                    s.is_valid(raise_exception=True)
                    s.save()
                    created += 1
            except Exception as e:  # report per row, keep going
                errors.append({"row": i, "error": str(getattr(e, "detail", e))})
        return Response({"created": created, "errors": errors})


class FacultyViewSet(BaseViewSet):
    queryset = FacultyProfile.objects.all()
    serializer_class = FacultySerializer
    write_roles = [ADMIN, HOD]
    dept_path = "department"
    search_fields = ["employee_id", "user__first_name", "user__last_name", "specialization"]
    ordering = ("employee_id",)


class StudentDocumentViewSet(BaseViewSet):
    queryset = StudentDocument.objects.all()
    write_roles = [ADMIN, HOD, STUDENT]
    student_path = "student"
    dept_path = "student__program__department"
    serializer_readonly = ()


class AdmissionViewSet(BaseViewSet):
    queryset = AdmissionApplication.objects.all()
    write_roles = [ADMIN, HOD]
    read_roles = [ADMIN, HOD]
    dept_path = "program__department"
    serializer_readonly = ("student",)
    search_fields = ["applicant_name", "email", "phone"]
    action_roles = {"admit": [ADMIN, HOD]}

    @action(detail=True, methods=["post"])
    def admit(self, request, pk=None):
        """Turns an application into a student account. Body: {batch, section?}"""
        app = self.get_object()
        if app.status == "ADMITTED":
            raise ValidationError("Already admitted.")
        batch = Batch.objects.filter(pk=request.data.get("batch"), program=app.program).first()
        if not batch:
            raise ValidationError({"batch": "Choose a batch of the applied program."})
        seq = StudentProfile.all_objects.filter(batch=batch).count() + 1
        enrollment_no = f"{str(batch.start_year)[-2:]}{app.program.code.replace('-', '')}{seq:04d}"
        parts = app.applicant_name.split(" ", 1)
        data = {"enrollment_no": enrollment_no, "first_name": parts[0], "last_name": parts[1] if len(parts) > 1 else "", "email": app.email,
                "phone": app.phone, "program": app.program_id, "batch": batch.id, "section": request.data.get("section") or None,
                "gender": app.gender, "admission_date": date.today().isoformat(), "current_semester": 1}
        if app.dob:
            data["dob"] = app.dob.isoformat()
        with transaction.atomic():
            s = StudentSerializer(data=data, context={"request": request})
            s.is_valid(raise_exception=True)
            profile = s.save()
            app.status, app.student = "ADMITTED", profile
            app.save()
        notify([profile.user], "Welcome to the university", f"Your enrollment number is {enrollment_no}.", category="ADMISSION")
        return Response({"enrollment_no": enrollment_no, "username": enrollment_no, "note": "Initial password is the configured default; ask the student to change it."})
