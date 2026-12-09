from datetime import date

from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.response import Response

from apps.accounts.models import User
from apps.core import pdf
from apps.core.roles import ACCOUNTS, ADMIN, ANY, EXAM_CELL, HOD, LIBRARIAN, STUDENT, WARDEN
from apps.core.viewsets import BaseViewSet
from apps.notifications.services import notify

from .models import CertificateRequest, Grievance, GrievanceComment
from .pdfs import certificate_pdf


class CertificateViewSet(BaseViewSet):
    queryset = CertificateRequest.objects.all()
    write_roles = [STUDENT, EXAM_CELL]
    student_path = "student"
    dept_path = "student__program__department"
    serializer_readonly = ("status", "certificate_no", "issued_on", "remarks")
    serializer_optional = ("student",)
    action_roles = {"issue": [ADMIN, EXAM_CELL], "reject": [ADMIN, EXAM_CELL], "download": ANY}
    select = ("student__user",)

    def perform_create(self, serializer):
        from apps.core.utils import student_of

        sp = student_of(self.request.user)
        if sp:
            serializer.save(student=sp)
        elif "student" not in serializer.validated_data:
            from rest_framework.exceptions import ValidationError

            raise ValidationError({"student": "Choose a student."})
        else:
            super().perform_create(serializer)

    @action(detail=True, methods=["post"])
    def issue(self, request, pk=None):
        c = self.get_object()
        c.status, c.issued_on = "ISSUED", date.today()
        c.certificate_no = c.certificate_no or f"CERT/{c.issued_on:%Y}/{c.pk:05d}"
        c.save()
        notify([c.student.user], "Certificate issued", f"Your {c.get_cert_type_display()} is ready to download.", "/certificates", "CERT")
        return Response({"certificate_no": c.certificate_no})

    @action(detail=True, methods=["post"])
    def reject(self, request, pk=None):
        c = self.get_object()
        c.status, c.remarks = "REJECTED", request.data.get("remarks", "")
        c.save()
        return Response({"status": "REJECTED"})

    @action(detail=True, methods=["get"])
    def download(self, request, pk=None):
        c = self.get_object()
        if c.status != "ISSUED":
            return Response({"detail": "Certificate is not issued yet."}, status=400)
        return pdf.pdf_response(certificate_pdf(c), f"{c.certificate_no.replace('/', '_')}.pdf")


ROUTE_TO = {"FEES": ACCOUNTS, "HOSTEL": WARDEN, "LIBRARY": LIBRARIAN, "ACADEMIC": HOD}


class GrievanceViewSet(BaseViewSet):
    queryset = Grievance.objects.all()
    write_roles = ANY
    serializer_readonly = ("raised_by", "resolved_on")
    search_fields = ["subject", "description"]
    action_roles = {"comment": ANY}

    def scope_queryset(self, qs):
        from django.db.models import Q

        u = self.request.user
        if u.role == ADMIN or u.is_superuser:
            return qs
        return qs.filter(Q(raised_by=u) | Q(assigned_to=u))

    def perform_create(self, serializer):
        g = serializer.save(raised_by=self.request.user)
        role = ROUTE_TO.get(g.category)
        if role and not g.assigned_to_id:
            q = User.objects.filter(role=role, is_active=True)
            if role == HOD and self.request.user.department_id:
                q = q.filter(department_id=self.request.user.department_id)
            g.assigned_to = q.first()
            g.save(update_fields=["assigned_to"])
        notify([g.assigned_to] if g.assigned_to else list(User.objects.filter(role=ADMIN)), f"New grievance: {g.subject}", g.description[:200], "/grievances", "HELPDESK")

    def perform_update(self, serializer):
        u = self.request.user
        if u.role == STUDENT and {"status", "assigned_to", "priority"} & set(serializer.validated_data):
            raise PermissionDenied("Students cannot change status, priority or assignee.")
        g = serializer.save()
        if g.status in ("RESOLVED", "CLOSED") and not g.resolved_on:
            g.resolved_on = timezone.now()
            g.save(update_fields=["resolved_on"])
            notify([g.raised_by], f"Grievance {g.get_status_display().lower()}", g.subject, "/grievances", "HELPDESK")

    def destroy(self, request, *args, **kwargs):
        if request.user.role != ADMIN and not request.user.is_superuser:
            raise PermissionDenied("Only admins can delete grievances.")
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=["get", "post"])
    def comment(self, request, pk=None):
        g = self.get_object()
        if request.method == "POST":
            GrievanceComment.objects.create(grievance=g, author=request.user, message=request.data.get("message", ""))
            other = g.assigned_to if request.user.id == g.raised_by_id else g.raised_by
            notify([other], f"New reply on: {g.subject}", request.data.get("message", "")[:200], "/grievances", "HELPDESK")
        return Response([{"id": c.id, "author": str(c.author), "message": c.message, "created_at": c.created_at} for c in g.comments.select_related("author")])
