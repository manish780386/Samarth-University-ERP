from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class LeaveRequest(BaseModel):
    TYPES = [("CASUAL", "Casual"), ("MEDICAL", "Medical"), ("DUTY", "On duty / event"), ("OTHER", "Other")]
    STATUS = [("PENDING", "Pending"), ("APPROVED", "Approved"), ("REJECTED", "Rejected"), ("CANCELLED", "Cancelled")]
    applicant = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="leave_requests")
    leave_type = models.CharField(max_length=10, choices=TYPES, default="CASUAL")
    from_date = models.DateField()
    to_date = models.DateField()
    reason = models.TextField()
    attachment = models.FileField(upload_to="leave/", null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="PENDING")
    decided_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    decided_on = models.DateTimeField(null=True, blank=True)
    remarks = models.CharField(max_length=250, blank=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.applicant.username} {self.from_date}..{self.to_date} ({self.status})"
