from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.db.models import F
from django.utils import timezone
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.core.roles import ADMIN, ANY, LIBRARIAN, STUDENT
from apps.core.viewsets import BaseViewSet
from apps.notifications.services import notify

from .models import Book, BookIssue


class BookViewSet(BaseViewSet):
    queryset = Book.objects.all()
    write_roles = [ADMIN, LIBRARIAN]
    search_fields = ["title", "author", "isbn", "category"]
    ordering = ("title",)


class BookIssueViewSet(BaseViewSet):
    queryset = BookIssue.objects.all()
    write_roles = [LIBRARIAN]
    select = ("book", "member")
    serializer_readonly = ("issued_on", "due_on", "returned_on", "fine_amount", "status", "issued_by")
    action_roles = {"return_book": [LIBRARIAN], "overdue": [LIBRARIAN], "mark_fine_paid": [LIBRARIAN]}
    search_fields = ["book__title", "member__username", "member__first_name"]

    def scope_queryset(self, qs):
        u = self.request.user
        return qs if u.role in (ADMIN, LIBRARIAN) or u.is_superuser else qs.filter(member=u)

    @transaction.atomic
    def perform_create(self, serializer):
        book, member = serializer.validated_data["book"], serializer.validated_data["member"]
        book = Book.objects.select_for_update().get(pk=book.pk)
        if book.copies_available < 1:
            raise ValidationError({"book": "No copies available."})
        open_issues = BookIssue.objects.filter(member=member, status="ISSUED")
        if member.role == STUDENT and open_issues.count() >= settings.LIBRARY_MAX_BOOKS_STUDENT:
            raise ValidationError({"member": f"Limit of {settings.LIBRARY_MAX_BOOKS_STUDENT} books reached."})
        if any(i.due_on < timezone.localdate() for i in open_issues):
            raise ValidationError({"member": "Member has overdue books."})
        days = settings.LIBRARY_LOAN_DAYS_STUDENT if member.role == STUDENT else settings.LIBRARY_LOAN_DAYS_STAFF
        today = timezone.localdate()
        issue = serializer.save(issued_on=today, due_on=today + timedelta(days=days), issued_by=self.request.user)
        book.copies_available -= 1
        book.save(update_fields=["copies_available"])
        notify([member], f"Book issued: {book.title}", f"Due on {issue.due_on}.", "/library", "LIBRARY")

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def return_book(self, request, pk=None):
        issue = self.get_object()
        if issue.status != "ISSUED":
            raise ValidationError("This book is already returned.")
        today = timezone.localdate()
        late = max((today - issue.due_on).days, 0)
        issue.returned_on, issue.status, issue.fine_amount = today, "RETURNED", late * settings.LIBRARY_FINE_PER_DAY
        issue.save()
        Book.objects.filter(pk=issue.book_id).update(copies_available=F("copies_available") + 1)
        return Response({"fine": issue.fine_amount, "late_days": late})

    @action(detail=True, methods=["post"])
    def mark_fine_paid(self, request, pk=None):
        issue = self.get_object()
        issue.fine_paid = True
        issue.save(update_fields=["fine_paid"])
        return Response({"ok": True})

    @action(detail=False, methods=["get"])
    def overdue(self, request):
        qs = self.get_queryset().filter(status="ISSUED", due_on__lt=timezone.localdate())
        return Response(self.get_serializer(qs, many=True).data)
