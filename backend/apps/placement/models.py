from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Company(BaseModel):
    name = models.CharField(max_length=150, unique=True)
    website = models.URLField(blank=True)
    industry = models.CharField(max_length=100, blank=True)
    hr_name = models.CharField(max_length=100, blank=True)
    hr_email = models.EmailField(blank=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "companies"
        ordering = ["name"]

    def __str__(self):
        return self.name


class JobPosting(BaseModel):
    TYPES = [("PLACEMENT", "Full-time placement"), ("INTERNSHIP", "Internship")]
    company = models.ForeignKey(Company, on_delete=models.CASCADE, related_name="jobs")
    title = models.CharField(max_length=150)
    job_type = models.CharField(max_length=12, choices=TYPES, default="PLACEMENT")
    description = models.TextField(blank=True)
    location = models.CharField(max_length=100, blank=True)
    ctc_lpa = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    min_cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    programs = models.ManyToManyField("academics.Program", blank=True, related_name="jobs")
    deadline = models.DateField()
    is_open = models.BooleanField(default=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.title} @ {self.company.name}"


class JobApplication(BaseModel):
    STATUS = [("APPLIED", "Applied"), ("SHORTLISTED", "Shortlisted"), ("INTERVIEW", "Interview"), ("SELECTED", "Selected"), ("REJECTED", "Rejected")]
    job = models.ForeignKey(JobPosting, on_delete=models.CASCADE, related_name="applications")
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="job_applications")
    resume = models.FileField(upload_to="resumes/", null=True, blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="APPLIED")
    remarks = models.CharField(max_length=250, blank=True)

    class Meta:
        unique_together = [("job", "student")]
        ordering = ["-id"]

    def __str__(self):
        return f"{self.student.enrollment_no} -> {self.job}"
