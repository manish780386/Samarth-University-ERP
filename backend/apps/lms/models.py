from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class CourseMaterial(BaseModel):
    offering = models.ForeignKey("academics.CourseOffering", on_delete=models.CASCADE, related_name="materials")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    file = models.FileField(upload_to="materials/", null=True, blank=True)
    link = models.URLField(blank=True)
    uploaded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return self.title


class Assignment(BaseModel):
    offering = models.ForeignKey("academics.CourseOffering", on_delete=models.CASCADE, related_name="assignments")
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    attachment = models.FileField(upload_to="assignments/", null=True, blank=True)
    due_at = models.DateTimeField()
    max_marks = models.DecimalField(max_digits=5, decimal_places=2, default=10)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-due_at"]

    def __str__(self):
        return self.title


class Submission(BaseModel):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="submissions")
    file = models.FileField(upload_to="submissions/", null=True, blank=True)
    text = models.TextField(blank=True)
    submitted_at = models.DateTimeField(auto_now=True)
    is_late = models.BooleanField(default=False)
    marks = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    feedback = models.TextField(blank=True)
    graded_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        unique_together = [("assignment", "student")]
        ordering = ["-submitted_at"]

    def __str__(self):
        return f"{self.assignment.title} by {self.student.enrollment_no}"
