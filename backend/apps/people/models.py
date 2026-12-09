from django.conf import settings
from django.db import models

from apps.core.models import BaseModel

GENDERS = [("M", "Male"), ("F", "Female"), ("O", "Other")]


class StudentProfile(BaseModel):
    STATUS = [("ACTIVE", "Active"), ("SUSPENDED", "Suspended"), ("DROPPED", "Dropped out"), ("ALUMNI", "Alumni")]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="student_profile")
    enrollment_no = models.CharField(max_length=30, unique=True)
    roll_no = models.CharField(max_length=20, blank=True)
    program = models.ForeignKey("academics.Program", on_delete=models.PROTECT, related_name="students")
    batch = models.ForeignKey("academics.Batch", on_delete=models.PROTECT, related_name="students")
    section = models.ForeignKey("academics.Section", null=True, blank=True, on_delete=models.SET_NULL, related_name="students")
    current_semester = models.PositiveSmallIntegerField(default=1)
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDERS, blank=True)
    blood_group = models.CharField(max_length=5, blank=True)
    guardian_name = models.CharField(max_length=120, blank=True)
    guardian_phone = models.CharField(max_length=20, blank=True)
    guardian_email = models.EmailField(blank=True)
    address = models.TextField(blank=True)
    admission_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=10, choices=STATUS, default="ACTIVE")

    class Meta:
        ordering = ["enrollment_no"]

    def __str__(self):
        return f"{self.enrollment_no} - {self.user.get_full_name() or self.user.username}"


class FacultyProfile(BaseModel):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="faculty_profile")
    employee_id = models.CharField(max_length=30, unique=True)
    department = models.ForeignKey("academics.Department", on_delete=models.PROTECT, related_name="faculty")
    designation = models.CharField(max_length=80, default="Assistant Professor")
    qualification = models.CharField(max_length=120, blank=True)
    specialization = models.CharField(max_length=150, blank=True)
    experience_years = models.PositiveSmallIntegerField(default=0)
    joining_date = models.DateField(null=True, blank=True)
    office_room = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["employee_id"]

    def __str__(self):
        return f"{self.employee_id} - {self.user.get_full_name() or self.user.username}"


class StudentDocument(BaseModel):
    TYPES = [("PHOTO", "Photo"), ("ID_PROOF", "ID proof"), ("MARKSHEET_10", "10th marksheet"), ("MARKSHEET_12", "12th marksheet"),
             ("TC", "Transfer certificate"), ("CASTE", "Category certificate"), ("OTHER", "Other")]
    student = models.ForeignKey(StudentProfile, on_delete=models.CASCADE, related_name="documents")
    doc_type = models.CharField(max_length=20, choices=TYPES)
    file = models.FileField(upload_to="student_docs/")
    verified = models.BooleanField(default=False)
    remarks = models.CharField(max_length=200, blank=True)

    def __str__(self):
        return f"{self.student.enrollment_no} {self.doc_type}"


class AdmissionApplication(BaseModel):
    STATUS = [("APPLIED", "Applied"), ("SHORTLISTED", "Shortlisted"), ("ADMITTED", "Admitted"), ("REJECTED", "Rejected")]
    applicant_name = models.CharField(max_length=150)
    email = models.EmailField()
    phone = models.CharField(max_length=20)
    program = models.ForeignKey("academics.Program", on_delete=models.PROTECT, related_name="applications")
    dob = models.DateField(null=True, blank=True)
    gender = models.CharField(max_length=1, choices=GENDERS, blank=True)
    previous_percentage = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    entrance_score = models.DecimalField(max_digits=7, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=12, choices=STATUS, default="APPLIED")
    remarks = models.CharField(max_length=250, blank=True)
    student = models.OneToOneField(StudentProfile, null=True, blank=True, on_delete=models.SET_NULL, related_name="application")

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.applicant_name} ({self.program.code})"
