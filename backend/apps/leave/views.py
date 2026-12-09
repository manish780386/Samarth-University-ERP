from django.db.models import Q
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.response import Response

from apps.attendance.models import AttendanceRecord
from apps.core.roles import ADMIN, ANY, FACULTY, HOD, STUDENT
from apps.core.viewsets import BaseViewSet
from apps.notifications.services import notify

from .models import LeaveRequest


def can_decide(approver, leave):
    a = leave.applicant
    if approver.role == ADMIN or approver.is_superuser:
        return a.pk != approver.pk
    if a.pk == approver.pk:
        return False
    same_dept = a.department_id and a.department_id == approver.department_id
    if a.role == STUDENT:
        return approver.role in (FACULTY, HOD) and same_dept
    if a.role == FACULTY:
        return approver.role == HOD and same_dept
    return False  # HOD and other staff -> admin only


class LeaveViewSet(BaseViewSet):
    queryset = LeaveRequest.objects.all()
    write_roles = ANY
    serializer_readonly = ("applicant", "status", "decided_by", "decided_on", "remarks")
    action_roles = {"decide": [FACULTY, HOD], "cancel": ANY}
    http_method_names = ["get", "post", "head", "options"]

    def scope_queryset(self, qs):
        u = self.request.user
        if u.role == ADMIN or u.is_superuser:
            return qs
        q = Q(applicant=u)
        if u.role in (FACULTY, HOD) and u.department_id:
            q |= Q(applicant__department_id=u.department_id)
        return qs.filter(q)

    def perform_create(self, serializer):
        d = serializer.validated_data
        if d["to_date"] < d["from_date"]:
            raise ValidationError({"to_date": "End date cannot be before start date."})
        obj = serializer.save(applicant=self.request.user)
        approvers = [] 
        from apps.accounts.models import User

        if self.request.user.role == STUDENT:
            approvers = User.objects.filter(role=HOD, department_id=obj.applicant.department_id)
        elif self.request.user.role == FACULTY:
            approvers = User.objects.filter(role=HOD, department_id=obj.applicant.department_id)
        else:
            approvers = User.objects.filter(role=ADMIN)
        notify(list(approvers), "Leave request pending", f"{obj.applicant.get_full_name()} requested leave {obj.from_date} to {obj.to_date}.", "/leave", "LEAVE")

    @action(detail=True, methods=["post"])
    def decide(self, request, pk=None):
        leave = self.get_object()
        if leave.status != "PENDING":
            raise ValidationError("This request is already decided.")
        if not can_decide(request.user, leave):
            raise PermissionDenied("You are not the approver for this request.")
        status = request.data.get("status")
        if status not in ("APPROVED", "REJECTED"):
            raise ValidationError({"status": "Use APPROVED or REJECTED."})
        leave.status, leave.decided_by, leave.decided_on, leave.remarks = status, request.user, timezone.now(), request.data.get("remarks", "")
        leave.save()
        if status == "APPROVED" and leave.applicant.role == STUDENT:  # absences inside approved leave don't count against attendance
            AttendanceRecord.objects.filter(student__user=leave.applicant, status="A", session__date__range=(leave.from_date, leave.to_date)).update(status="L")
        notify([leave.applicant], f"Leave {status.lower()}", leave.remarks, "/leave", "LEAVE")
        return Response({"status": status})

    @action(detail=True, methods=["post"])
    def cancel(self, request, pk=None):
        leave = self.get_object()
        if leave.applicant_id != request.user.id or leave.status != "PENDING":
            raise PermissionDenied("Only your own pending requests can be cancelled.")
        leave.status = "CANCELLED"
        leave.save(update_fields=["status"])
        return Response({"status": "CANCELLED"})
