from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response

from apps.core.roles import ADMIN, ANY, PLACEMENT, STUDENT
from apps.core.utils import student_of
from apps.core.viewsets import BaseViewSet
from apps.exams.services import cgpa_for
from apps.notifications.services import notify

from .models import Company, JobApplication, JobPosting


class CompanyViewSet(BaseViewSet):
    queryset = Company.objects.all()
    write_roles = [ADMIN, PLACEMENT]
    search_fields = ["name", "industry"]
    ordering = ("name",)


class JobViewSet(BaseViewSet):
    queryset = JobPosting.objects.all()
    write_roles = [ADMIN, PLACEMENT]
    serializer_readonly = ("created_by",)
    select = ("company",)
    action_roles = {"apply": [STUDENT]}
    parser_classes = [JSONParser, FormParser, MultiPartParser]
    search_fields = ["title", "company__name"]

    def perform_create(self, serializer):
        job = serializer.save(created_by=self.request.user)
        from apps.accounts.models import User

        progs = list(job.programs.values_list("id", flat=True))
        users = User.objects.filter(role=STUDENT, is_active=True)
        if progs:
            users = users.filter(student_profile__program_id__in=progs)
        notify(list(users), f"New opening: {job.title} at {job.company.name}", f"Apply before {job.deadline}.", "/jobs", "PLACEMENT")

    @action(detail=True, methods=["post"])
    def apply(self, request, pk=None):
        job, sp = self.get_object(), student_of(request.user)
        if not sp:
            raise ValidationError("No student profile.")
        if not job.is_open or job.deadline < timezone.localdate():
            raise ValidationError("Applications are closed for this job.")
        progs = set(job.programs.values_list("id", flat=True))
        if progs and sp.program_id not in progs:
            raise ValidationError("Your programme is not eligible for this opening.")
        cg = cgpa_for(sp, published_only=True)
        if cg < float(job.min_cgpa):
            raise ValidationError(f"Minimum CGPA {job.min_cgpa} required (yours: {cg}).")
        app, created = JobApplication.objects.get_or_create(job=job, student=sp)
        if request.FILES.get("resume"):
            app.resume = request.FILES["resume"]
            app.save()
        if not created:
            raise ValidationError("You have already applied.")
        return Response({"id": app.id, "cgpa": cg}, status=201)


class JobApplicationViewSet(BaseViewSet):
    queryset = JobApplication.objects.all()
    write_roles = [ADMIN, PLACEMENT]
    student_path = "student"
    select = ("job__company", "student__user")
    serializer_readonly = ("job", "student", "resume")

    def perform_update(self, serializer):
        old = serializer.instance.status
        super().perform_update(serializer)
        obj = serializer.instance
        if obj.status != old:
            notify([obj.student.user], f"Application update: {obj.job.title}", f"Status: {obj.get_status_display()}", "/applications", "PLACEMENT")
