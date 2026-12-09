from decimal import Decimal

from django.conf import settings
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from apps.core.models import BaseModel


class FeeStructure(BaseModel):
    program = models.ForeignKey("academics.Program", on_delete=models.PROTECT, related_name="fee_structures")
    academic_year = models.ForeignKey("academics.AcademicYear", on_delete=models.PROTECT, related_name="fee_structures")
    semester_number = models.PositiveSmallIntegerField()
    title = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    due_date = models.DateField()
    late_fine_per_day = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.title} ({self.program.code} Sem {self.semester_number})"


class FeeInvoice(BaseModel):
    STATUS = [("PENDING", "Pending"), ("PARTIAL", "Partially paid"), ("PAID", "Paid"), ("WAIVED", "Waived")]
    invoice_no = models.CharField(max_length=30, unique=True, blank=True)
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="invoices")
    structure = models.ForeignKey(FeeStructure, null=True, blank=True, on_delete=models.SET_NULL, related_name="invoices")
    title = models.CharField(max_length=120)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    due_date = models.DateField()
    fine_amount = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # frozen once paid
    status = models.CharField(max_length=10, choices=STATUS, default="PENDING")

    class Meta:
        ordering = ["-id"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.invoice_no:
            self.invoice_no = f"INV-{timezone.localdate():%Y}-{self.pk:06d}"
            super().save(update_fields=["invoice_no"])

    @property
    def paid_amount(self):
        v = getattr(self, "_paid", None)
        if v is None:
            v = self.payments.aggregate(s=Sum("amount"))["s"] or 0
        return Decimal(v)

    @property
    def base_due(self):
        return self.amount - self.discount

    @property
    def live_fine(self):
        per_day = self.structure.late_fine_per_day if self.structure_id else Decimal(0)
        days = (timezone.localdate() - self.due_date).days
        return per_day * max(days, 0)

    @property
    def fine(self):
        return self.fine_amount if self.status in ("PAID", "WAIVED") else self.live_fine

    @property
    def balance(self):
        if self.status == "WAIVED":
            return Decimal(0)
        return max(self.base_due + self.fine - self.paid_amount, Decimal(0))

    def __str__(self):
        return f"{self.invoice_no} - {self.title}"


class Payment(BaseModel):
    MODES = [("CASH", "Cash"), ("UPI", "UPI"), ("CARD", "Card"), ("NETBANKING", "Net banking"), ("CHEQUE", "Cheque / DD"), ("ONLINE", "Online portal")]
    invoice = models.ForeignKey(FeeInvoice, on_delete=models.PROTECT, related_name="payments")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    mode = models.CharField(max_length=12, choices=MODES, default="CASH")
    reference = models.CharField(max_length=80, blank=True)
    receipt_no = models.CharField(max_length=30, unique=True, blank=True)
    paid_on = models.DateTimeField(default=timezone.now)
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-paid_on"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.receipt_no:
            self.receipt_no = f"RCP-{timezone.localdate():%Y%m%d}-{self.pk:06d}"
            super().save(update_fields=["receipt_no"])

    def __str__(self):
        return f"{self.receipt_no} Rs.{self.amount}"
