from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class CertificateRequest(BaseModel):
    TYPES = [("BONAFIDE", "Bonafide certificate"), ("CHARACTER", "Character certificate"), ("NOC", "No-objection certificate"), ("MIGRATION", "Migration certificate")]
    STATUS = [("REQUESTED", "Requested"), ("ISSUED", "Issued"), ("REJECTED", "Rejected")]
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="certificate_requests")
    cert_type = models.CharField(max_length=12, choices=TYPES)
    purpose = models.CharField(max_length=250, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="REQUESTED")
    certificate_no = models.CharField(max_length=30, blank=True)
    issued_on = models.DateField(null=True, blank=True)
    remarks = models.CharField(max_length=250, blank=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.get_cert_type_display()} - {self.student.enrollment_no}"


class Grievance(BaseModel):
    CATEGORY = [("ACADEMIC", "Academic"), ("FEES", "Fees"), ("HOSTEL", "Hostel"), ("LIBRARY", "Library"), ("TRANSPORT", "Transport"), ("IT", "IT / Network"), ("OTHER", "Other")]
    PRIORITY = [("LOW", "Low"), ("MEDIUM", "Medium"), ("HIGH", "High")]
    STATUS = [("OPEN", "Open"), ("IN_PROGRESS", "In progress"), ("RESOLVED", "Resolved"), ("CLOSED", "Closed")]
    raised_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="grievances")
    category = models.CharField(max_length=10, choices=CATEGORY, default="OTHER")
    subject = models.CharField(max_length=200)
    description = models.TextField()
    priority = models.CharField(max_length=6, choices=PRIORITY, default="MEDIUM")
    status = models.CharField(max_length=12, choices=STATUS, default="OPEN")
    assigned_to = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="assigned_grievances")
    resolved_on = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"#{self.pk} {self.subject}"


class GrievanceComment(BaseModel):
    grievance = models.ForeignKey(Grievance, on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    message = models.TextField()

    class Meta:
        ordering = ["id"]

    def __str__(self):
        return f"Comment on #{self.grievance_id}"
