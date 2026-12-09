from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.db.models import Count, DecimalField, Sum, Value
from django.db.models.functions import Coalesce
from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.exceptions import ValidationError
from rest_framework.response import Response

from apps.core import pdf
from apps.core.roles import ACCOUNTS, ADMIN, ANY, HOD, STUDENT
from apps.core.serializers import BaseSerializer
from apps.core.viewsets import BaseViewSet
from apps.notifications.services import notify
from apps.people.models import StudentProfile

from .models import FeeInvoice, FeeStructure, Payment


class FeeStructureViewSet(BaseViewSet):
    queryset = FeeStructure.objects.all()
    read_roles = [ACCOUNTS, HOD]
    write_roles = [ACCOUNTS]
    dept_path = "program__department"
    action_roles = {"generate_invoices": [ACCOUNTS]}

    @action(detail=True, methods=["post"])
    @transaction.atomic
    def generate_invoices(self, request, pk=None):
        fs = self.get_object()
        studs = StudentProfile.objects.filter(program=fs.program, current_semester=fs.semester_number, status="ACTIVE")
        have = set(FeeInvoice.objects.filter(structure=fs).values_list("student_id", flat=True))
        made = []
        for s in studs.select_related("user"):
            if s.id not in have:
                FeeInvoice.objects.create(student=s, structure=fs, title=fs.title, amount=fs.amount, due_date=fs.due_date)
                made.append(s.user)
        notify(made, f"New fee invoice: {fs.title}", f"Amount Rs.{fs.amount}, due {fs.due_date}.", "/fees", "FEES")
        return Response({"created": len(made), "skipped_existing": len(have)})


class InvoiceSerializer(BaseSerializer):
    paid_amount = serializers.ReadOnlyField()
    fine = serializers.ReadOnlyField()
    balance = serializers.ReadOnlyField()
    student_name = serializers.CharField(source="student.user.get_full_name", read_only=True)

    class Meta:
        model = FeeInvoice
        exclude = ("is_deleted", "deleted_at")
        read_only_fields = ("invoice_no", "status", "fine_amount")


class InvoiceViewSet(BaseViewSet):
    queryset = FeeInvoice.objects.all()
    serializer_class = InvoiceSerializer
    read_roles = [ACCOUNTS, HOD, STUDENT]
    write_roles = [ACCOUNTS]
    student_path = "student"
    dept_path = "student__program__department"
    search_fields = ["invoice_no", "student__enrollment_no", "student__user__first_name"]
    action_roles = {"pay": [ACCOUNTS], "pay_online": [STUDENT], "waive": [ACCOUNTS], "dues": [ACCOUNTS, HOD]}

    def get_queryset(self):
        return super().get_queryset().select_related("student__user", "structure").annotate(
            _paid=Coalesce(Sum("payments__amount"), Value(0), output_field=DecimalField()))

    def _record(self, inv, amount, mode, ref, by):
        if inv.status in ("PAID", "WAIVED"):
            raise ValidationError("This invoice is already settled.")
        try:
            amount = Decimal(str(amount))
        except InvalidOperation:
            raise ValidationError({"amount": "Enter a valid amount."})
        fine, due = inv.live_fine, inv.balance
        if amount <= 0 or amount > due:
            raise ValidationError({"amount": f"Amount must be between 1 and the balance (Rs.{due})."})
        with transaction.atomic():
            pay = Payment.objects.create(invoice=inv, amount=amount, mode=mode, reference=ref, received_by=by)
            if inv.paid_amount + amount >= inv.base_due + fine:
                inv.status, inv.fine_amount = "PAID", fine
            else:
                inv.status = "PARTIAL"
            inv.save()
        return pay

    @action(detail=True, methods=["post"])
    def pay(self, request, pk=None):
        inv = self.get_object()
        p = self._record(inv, request.data.get("amount"), request.data.get("mode", "CASH"), request.data.get("reference", ""), request.user)
        notify([inv.student.user], "Payment received", f"Receipt {p.receipt_no} for Rs.{p.amount}.", "/fees", "FEES")
        return Response({"receipt_no": p.receipt_no, "payment": p.id})

    @action(detail=True, methods=["post"])
    def pay_online(self, request, pk=None):
        """SIMULATED gateway. Replace the body with Razorpay/PayU order creation + webhook verification for production."""
        inv = self.get_object()
        amount = request.data.get("amount") or inv.balance
        p = self._record(inv, amount, "ONLINE", f"SIM-{inv.pk}-{Payment.objects.count() + 1}", request.user)
        return Response({"receipt_no": p.receipt_no, "payment": p.id})

    @action(detail=True, methods=["post"])
    def waive(self, request, pk=None):
        inv = self.get_object()
        inv.status, inv.fine_amount = "WAIVED", 0
        inv.save()
        return Response({"status": "WAIVED"})

    @action(detail=False, methods=["get"])
    def dues(self, request):
        qs = FeeInvoice.objects.filter(status__in=["PENDING", "PARTIAL"])
        if request.user.role == "HOD":
            qs = qs.filter(student__program__department_id=request.user.department_id)
        rows = []
        for inv in qs.select_related("student__user", "structure").annotate(_paid=Coalesce(Sum("payments__amount"), Value(0), output_field=DecimalField())):
            rows.append({"invoice": inv.id, "invoice_no": inv.invoice_no, "student": inv.student.enrollment_no, "name": inv.student.user.get_full_name(),
                         "balance": inv.balance, "due_date": inv.due_date, "overdue": inv.due_date < __import__("datetime").date.today()})
        return Response(rows)


class PaymentViewSet(BaseViewSet):
    queryset = Payment.objects.all()
    read_roles = [ACCOUNTS, HOD, STUDENT]
    write_roles = []
    http_method_names = ["get", "head", "options"]
    student_path = "invoice__student"
    dept_path = "invoice__student__program__department"
    select = ("invoice__student__user",)
    action_roles = {"receipt": ANY}

    @action(detail=True, methods=["get"])
    def receipt(self, request, pk=None):
        p = self.get_object()
        st = pdf.styles()
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, Spacer

        story = []
        pdf.header(story, "FEE RECEIPT")
        story.append(Spacer(1, 10))
        rows = [["Receipt No.", p.receipt_no], ["Date", p.paid_on.strftime("%d %b %Y, %H:%M")], ["Student", f"{p.invoice.student.user.get_full_name()} ({p.invoice.student.enrollment_no})"],
                ["Invoice", f"{p.invoice.invoice_no} - {p.invoice.title}"], ["Mode", p.get_mode_display() + (f" ({p.reference})" if p.reference else "")], ["Amount paid", f"Rs. {p.amount}"]]
        story.append(pdf.table([["Detail", "Value"]] + rows, widths=[45 * mm, 120 * mm]))
        story.append(Spacer(1, 24))
        story.append(Paragraph("Accounts Office - system generated receipt, no signature required.", st["small"]))
        return pdf.pdf_response(pdf.render(story), f"{p.receipt_no}.pdf")
