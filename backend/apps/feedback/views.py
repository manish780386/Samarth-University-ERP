from django.db.models import Avg, Count
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.academics.models import Enrollment
from apps.core.roles import ADMIN, FACULTY, HOD, STUDENT
from apps.core.serializers import BaseSerializer
from apps.core.utils import student_of
from apps.core.viewsets import BaseViewSet

from .models import CourseFeedback


class FeedbackSerializer(BaseSerializer):
    class Meta:
        model = CourseFeedback
        exclude = ("is_deleted", "deleted_at")
        read_only_fields = ("student",)

    def to_representation(self, inst):
        data = super().to_representation(inst)
        req = self.context.get("request")
        if req and req.user.role != ADMIN:  # feedback is anonymous to faculty / HODs
            for k in ("student", "student_label"):
                data.pop(k, None)
            data["label"] = f"Feedback #{inst.pk}"
        return data


class FeedbackViewSet(BaseViewSet):
    queryset = CourseFeedback.objects.all()
    serializer_class = FeedbackSerializer
    write_roles = [STUDENT]
    student_path = "student"
    faculty_path = "offering__faculty"
    dept_path = "offering__subject__department"
    http_method_names = ["get", "post", "head", "options"]
    select = ("offering__subject", "offering__section__batch__program")
    action_roles = {"summary": [ADMIN, HOD, FACULTY]}

    def perform_create(self, serializer):
        sp = student_of(self.request.user)
        off = serializer.validated_data["offering"]
        if not sp or not Enrollment.objects.filter(student=sp, offering=off).exists():
            raise PermissionDenied("You can only review courses you are enrolled in.")
        serializer.save(student=sp)

    @action(detail=False, methods=["get"])
    def summary(self, request):
        rows = self.get_queryset().values("offering", "offering__subject__code", "offering__subject__name", "offering__faculty__first_name", "offering__faculty__last_name").annotate(
            n=Count("id"), teaching=Avg("teaching_quality"), content=Avg("course_content"), engagement=Avg("engagement"), punctuality=Avg("punctuality"))
        out = []
        for r in rows:
            avg = (r["teaching"] + r["content"] + r["engagement"] + r["punctuality"]) / 4
            out.append({"offering": r["offering"], "subject": f'{r["offering__subject__code"]} {r["offering__subject__name"]}',
                        "faculty": f'{r["offering__faculty__first_name"] or ""} {r["offering__faculty__last_name"] or ""}'.strip(), "responses": r["n"],
                        "teaching": round(r["teaching"], 2), "content": round(r["content"], 2), "engagement": round(r["engagement"], 2),
                        "punctuality": round(r["punctuality"], 2), "overall": round(avg, 2)})
        return Response(out)
