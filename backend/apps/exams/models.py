from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class GradeScale(BaseModel):
    min_percent = models.DecimalField(max_digits=5, decimal_places=2)
    grade = models.CharField(max_length=3)
    points = models.DecimalField(max_digits=4, decimal_places=2)

    class Meta:
        ordering = ["-min_percent"]

    def __str__(self):
        return f"{self.grade} (>= {self.min_percent}%)"


class Exam(BaseModel):
    TYPES = [("INTERNAL", "Internal test"), ("MIDSEM", "Mid-semester"), ("PRACTICAL", "Practical"), ("ENDSEM", "End-semester"), ("SUPPLEMENTARY", "Supplementary")]
    name = models.CharField(max_length=120)
    exam_type = models.CharField(max_length=15, choices=TYPES)
    semester = models.ForeignKey("academics.Semester", on_delete=models.PROTECT, related_name="exams")
    start_date = models.DateField(null=True, blank=True)
    end_date = models.DateField(null=True, blank=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.name} ({self.semester})"


class ExamSchedule(BaseModel):
    exam = models.ForeignKey(Exam, on_delete=models.CASCADE, related_name="schedules")
    offering = models.ForeignKey("academics.CourseOffering", on_delete=models.CASCADE, related_name="exam_schedules")
    date = models.DateField()
    start_time = models.TimeField(null=True, blank=True)
    end_time = models.TimeField(null=True, blank=True)
    room = models.ForeignKey("timetable.Room", null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    max_marks = models.DecimalField(max_digits=6, decimal_places=2, default=100)
    is_locked = models.BooleanField(default=False)

    class Meta:
        unique_together = [("exam", "offering")]
        ordering = ["date", "start_time"]

    def __str__(self):
        return f"{self.exam.name} - {self.offering}"


class Mark(BaseModel):
    schedule = models.ForeignKey(ExamSchedule, on_delete=models.CASCADE, related_name="marks")
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="marks")
    marks_obtained = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    is_absent = models.BooleanField(default=False)
    entered_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        unique_together = [("schedule", "student")]

    def __str__(self):
        return f"{self.student.enrollment_no} {self.marks_obtained}/{self.schedule.max_marks}"


class SubjectResult(BaseModel):
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="subject_results")
    offering = models.ForeignKey("academics.CourseOffering", on_delete=models.CASCADE, related_name="results")
    subject = models.ForeignKey("academics.Subject", on_delete=models.PROTECT, related_name="results")
    semester = models.ForeignKey("academics.Semester", on_delete=models.PROTECT, related_name="subject_results")
    internal_marks = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    external_marks = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    total_marks = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    max_total = models.DecimalField(max_digits=6, decimal_places=2, default=100)
    percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    grade = models.CharField(max_length=3, blank=True)
    grade_points = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    credits = models.PositiveSmallIntegerField(default=0)
    passed = models.BooleanField(default=False)
    is_published = models.BooleanField(default=False)

    class Meta:
        unique_together = [("student", "offering")]
        ordering = ["semester", "subject"]

    def __str__(self):
        return f"{self.student.enrollment_no} {self.subject.code} {self.grade}"


class SemesterResult(BaseModel):
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="semester_results")
    semester = models.ForeignKey("academics.Semester", on_delete=models.PROTECT, related_name="semester_results")
    sgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    cgpa = models.DecimalField(max_digits=4, decimal_places=2, default=0)
    credits_total = models.PositiveSmallIntegerField(default=0)
    credits_earned = models.PositiveSmallIntegerField(default=0)
    backlogs = models.PositiveSmallIntegerField(default=0)
    is_published = models.BooleanField(default=False)

    class Meta:
        unique_together = [("student", "semester")]
        ordering = ["student", "semester"]

    def __str__(self):
        return f"{self.student.enrollment_no} {self.semester} SGPA {self.sgpa}"


class RevaluationRequest(BaseModel):
    STATUS = [("REQUESTED", "Requested"), ("IN_REVIEW", "In review"), ("COMPLETED", "Completed"), ("REJECTED", "Rejected")]
    subject_result = models.ForeignKey(SubjectResult, on_delete=models.CASCADE, related_name="revaluations")
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="revaluations")
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="REQUESTED")
    new_external_marks = models.DecimalField(max_digits=6, decimal_places=2, null=True, blank=True)
    remarks = models.CharField(max_length=250, blank=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"Reval {self.subject_result} ({self.status})"
