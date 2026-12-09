from django.db.models import Q
from django.utils import timezone

from apps.accounts.models import User
from apps.core.roles import ACCOUNTS, ADMIN, EXAM_CELL, FACULTY, HOD, LIBRARIAN, PLACEMENT, STUDENT, WARDEN
from apps.core.utils import student_of
from apps.core.viewsets import BaseViewSet
from apps.notifications.services import notify
from apps.people.models import StudentProfile

from .models import Notice


class NoticeViewSet(BaseViewSet):
    queryset = Notice.objects.all()
    write_roles = [HOD, FACULTY, EXAM_CELL, ACCOUNTS, LIBRARIAN, WARDEN, PLACEMENT]
    search_fields = ["title", "body"]
    serializer_readonly = ("created_by",)

    def scope_queryset(self, qs):
        u = self.request.user
        if u.role == ADMIN or u.is_superuser:
            return qs
        today = timezone.localdate()
        live = Q(expires_on__isnull=True) | Q(expires_on__gte=today)
        q = Q(audience="ALL")
        if u.role == STUDENT:
            sp = student_of(u)
            q |= Q(audience="STUDENTS")
            if sp:
                q |= Q(audience="DEPARTMENT", department=sp.program.department_id) | Q(audience="BATCH", batch=sp.batch_id) | Q(audience="SECTION", section=sp.section_id)
        else:
            q |= Q(audience="FACULTY")
            if u.department_id:
                q |= Q(audience="DEPARTMENT", department=u.department_id)
        return qs.filter((q & live) | Q(created_by=u))

    def perform_create(self, serializer):
        notice = serializer.save(created_by=self.request.user)
        from apps.core.audit import audit

        audit(self.request, "CREATE", notice)
        a = notice.audience
        users = User.objects.filter(is_active=True)
        if a == "STUDENTS":
            users = users.filter(role=STUDENT)
        elif a == "FACULTY":
            users = users.exclude(role=STUDENT)
        elif a == "DEPARTMENT" and notice.department_id:
            users = users.filter(department_id=notice.department_id)
        elif a == "BATCH" and notice.batch_id:
            users = users.filter(student_profile__batch_id=notice.batch_id)
        elif a == "SECTION" and notice.section_id:
            users = users.filter(student_profile__section_id=notice.section_id)
        notify(list(users.exclude(pk=self.request.user.pk)), notice.title, notice.body[:200], "/notices", "NOTICE")
