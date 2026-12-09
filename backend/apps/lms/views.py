from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.academics.models import Enrollment
from apps.core.roles import ADMIN, FACULTY, HOD, STUDENT
from apps.core.utils import student_of
from apps.core.viewsets import BaseViewSet, ensure_faculty_owns
from apps.notifications.services import notify

from .models import Assignment, CourseMaterial, Submission


class _OfferingContent(BaseViewSet):
    write_roles = [FACULTY, HOD]
    student_path = "offering__enrollments__student"
    faculty_path = "offering__faculty"
    dept_path = "offering__subject__department"
    select = ("offering__subject", "offering__section__batch__program")
    owner_field = "uploaded_by"

    def perform_create(self, serializer):
        ensure_faculty_owns(self.request.user, serializer.validated_data["offering"])
        obj = serializer.save(**{self.owner_field: self.request.user})
        from apps.core.audit import audit

        audit(self.request, "CREATE", obj)
        self.after_create(obj)

    def after_create(self, obj):
        pass


class MaterialViewSet(_OfferingContent):
    queryset = CourseMaterial.objects.all()
    serializer_readonly = ("uploaded_by",)

    def after_create(self, obj):
        users = [e.student.user for e in Enrollment.objects.filter(offering=obj.offering).select_related("student__user")]
        notify(users, f"New material: {obj.title}", obj.offering.subject.name, "/materials", "LMS")


class AssignmentViewSet(_OfferingContent):
    queryset = Assignment.objects.all()
    owner_field = "created_by"
    serializer_readonly = ("created_by",)

    def after_create(self, obj):
        users = [e.student.user for e in Enrollment.objects.filter(offering=obj.offering).select_related("student__user")]
        notify(users, f"New assignment: {obj.title}", f"Due {obj.due_at:%d %b %H:%M}", "/assignments", "LMS")


class SubmissionViewSet(BaseViewSet):
    queryset = Submission.objects.all()
    write_roles = [STUDENT, FACULTY, HOD]
    student_path = "student"
    faculty_path = "assignment__offering__faculty"
    dept_path = "assignment__offering__subject__department"
    select = ("assignment__offering__subject", "student__user")
    serializer_readonly = ("student", "is_late", "marks", "feedback", "graded_by")
    action_roles = {"grade": [FACULTY, HOD]}

    def perform_create(self, serializer):
        sp = student_of(self.request.user)
        if not sp:
            raise PermissionDenied("Only students can submit.")
        a = serializer.validated_data["assignment"]
        if not Enrollment.objects.filter(student=sp, offering=a.offering).exists():
            raise ValidationError("You are not enrolled in this course.")
        serializer.save(student=sp, is_late=timezone.now() > a.due_at)

    def perform_update(self, serializer):
        if self.request.user.role != STUDENT:
            raise PermissionDenied("Use the grade action.")
        a = serializer.instance.assignment
        serializer.save(is_late=timezone.now() > a.due_at)

    @action(detail=True, methods=["post"])
    def grade(self, request, pk=None):
        sub = self.get_object()
        ensure_faculty_owns(request.user, sub.assignment.offering)
        try:
            marks = float(request.data.get("marks"))
        except (TypeError, ValueError):
            raise ValidationError({"marks": "Enter marks."})
        if marks < 0 or marks > float(sub.assignment.max_marks):
            raise ValidationError({"marks": f"Marks must be between 0 and {sub.assignment.max_marks}."})
        sub.marks, sub.feedback, sub.graded_by = marks, request.data.get("feedback", ""), request.user
        sub.save()
        notify([sub.student.user], f"Graded: {sub.assignment.title}", f"You scored {marks}/{sub.assignment.max_marks}.", "/assignments", "LMS")
        return Response({"marks": marks})
