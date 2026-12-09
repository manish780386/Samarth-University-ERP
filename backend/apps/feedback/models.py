from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models

from apps.core.models import BaseModel

R = [MinValueValidator(1), MaxValueValidator(5)]


class CourseFeedback(BaseModel):
    offering = models.ForeignKey("academics.CourseOffering", on_delete=models.CASCADE, related_name="feedback")
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="feedback")
    teaching_quality = models.PositiveSmallIntegerField(validators=R)
    course_content = models.PositiveSmallIntegerField(validators=R)
    engagement = models.PositiveSmallIntegerField(validators=R)
    punctuality = models.PositiveSmallIntegerField(validators=R)
    comments = models.TextField(blank=True)

    class Meta:
        unique_together = [("offering", "student")]
        ordering = ["-id"]

    def __str__(self):
        return f"Feedback {self.offering}"
