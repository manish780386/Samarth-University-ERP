from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Department(BaseModel):
    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return f"{self.name} ({self.code})"


class Program(BaseModel):
    LEVELS = [("UG", "Undergraduate"), ("PG", "Postgraduate"), ("DIPLOMA", "Diploma"), ("PHD", "PhD")]
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="programs")
    code = models.CharField(max_length=15, unique=True)
    name = models.CharField(max_length=120)
    level = models.CharField(max_length=10, choices=LEVELS, default="UG")
    duration_semesters = models.PositiveSmallIntegerField(default=8)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class AcademicYear(BaseModel):
    name = models.CharField(max_length=20, unique=True)  # 2026-27
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta:
        ordering = ["-start_date"]

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if self.is_current:
            AcademicYear.objects.exclude(pk=self.pk).update(is_current=False)

    def __str__(self):
        return self.name


class Batch(BaseModel):
    program = models.ForeignKey(Program, on_delete=models.PROTECT, related_name="batches")
    start_year = models.PositiveSmallIntegerField()

    class Meta:
        unique_together = [("program", "start_year")]
        ordering = ["-start_year"]
        verbose_name_plural = "batches"

    def __str__(self):
        return f"{self.program.code} {self.start_year}"


class Semester(BaseModel):
    batch = models.ForeignKey(Batch, on_delete=models.PROTECT, related_name="semesters")
    academic_year = models.ForeignKey(AcademicYear, on_delete=models.PROTECT, related_name="semesters")
    number = models.PositiveSmallIntegerField()
    start_date = models.DateField()
    end_date = models.DateField()
    is_current = models.BooleanField(default=False)

    class Meta:
        unique_together = [("batch", "number")]
        ordering = ["batch", "number"]

    def __str__(self):
        return f"{self.batch} / Sem {self.number}"


class Section(BaseModel):
    batch = models.ForeignKey(Batch, on_delete=models.PROTECT, related_name="sections")
    name = models.CharField(max_length=10)
    capacity = models.PositiveSmallIntegerField(default=60)

    class Meta:
        unique_together = [("batch", "name")]
        ordering = ["batch", "name"]

    def __str__(self):
        return f"{self.batch.program.code}-{self.batch.start_year}-{self.name}"


class Subject(BaseModel):
    TYPES = [("THEORY", "Theory"), ("LAB", "Lab / Practical"), ("ELECTIVE", "Elective"), ("PROJECT", "Project")]
    code = models.CharField(max_length=20, unique=True)
    name = models.CharField(max_length=150)
    department = models.ForeignKey(Department, on_delete=models.PROTECT, related_name="subjects")
    program = models.ForeignKey(Program, null=True, blank=True, on_delete=models.SET_NULL, related_name="subjects")
    semester_number = models.PositiveSmallIntegerField(default=1)
    credits = models.PositiveSmallIntegerField(default=3)
    subject_type = models.CharField(max_length=10, choices=TYPES, default="THEORY")
    max_internal = models.PositiveSmallIntegerField(default=40)
    max_external = models.PositiveSmallIntegerField(default=60)

    class Meta:
        ordering = ["code"]

    def __str__(self):
        return f"{self.code} - {self.name}"


class CourseOffering(BaseModel):
    """A subject taught to a section in a semester by a faculty member."""

    subject = models.ForeignKey(Subject, on_delete=models.PROTECT, related_name="offerings")
    section = models.ForeignKey(Section, on_delete=models.PROTECT, related_name="offerings")
    semester = models.ForeignKey(Semester, on_delete=models.PROTECT, related_name="offerings")
    faculty = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="teaching")

    class Meta:
        unique_together = [("subject", "section", "semester")]
        ordering = ["semester", "subject"]

    def __str__(self):
        return f"{self.subject.code} / {self.section}"


class Enrollment(BaseModel):
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="enrollments")
    offering = models.ForeignKey(CourseOffering, on_delete=models.CASCADE, related_name="enrollments")

    class Meta:
        unique_together = [("student", "offering")]

    def __str__(self):
        return f"{self.student.enrollment_no} -> {self.offering}"
