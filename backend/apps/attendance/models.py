from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class AttendanceSession(BaseModel):
    offering = models.ForeignKey("academics.CourseOffering", on_delete=models.CASCADE, related_name="attendance_sessions")
    date = models.DateField()
    period = models.PositiveSmallIntegerField(default=1)
    topic = models.CharField(max_length=200, blank=True)
    marked_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        unique_together = [("offering", "date", "period")]
        ordering = ["-date", "period"]

    def __str__(self):
        return f"{self.offering} {self.date} P{self.period}"


class AttendanceRecord(BaseModel):
    STATUS = [("P", "Present"), ("A", "Absent"), ("L", "On leave"), ("OD", "On duty")]
    session = models.ForeignKey(AttendanceSession, on_delete=models.CASCADE, related_name="records")
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="attendance")
    status = models.CharField(max_length=2, choices=STATUS, default="P")

    class Meta:
        unique_together = [("session", "student")]

    def __str__(self):
        return f"{self.student.enrollment_no} {self.status}"
