from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Notice(BaseModel):
    AUDIENCE = [("ALL", "Everyone"), ("STUDENTS", "All students"), ("FACULTY", "All staff"), ("DEPARTMENT", "A department"), ("BATCH", "A batch"), ("SECTION", "A section")]
    title = models.CharField(max_length=200)
    body = models.TextField()
    audience = models.CharField(max_length=12, choices=AUDIENCE, default="ALL")
    department = models.ForeignKey("academics.Department", null=True, blank=True, on_delete=models.CASCADE, related_name="notices")
    batch = models.ForeignKey("academics.Batch", null=True, blank=True, on_delete=models.CASCADE, related_name="notices")
    section = models.ForeignKey("academics.Section", null=True, blank=True, on_delete=models.CASCADE, related_name="notices")
    attachment = models.FileField(upload_to="notices/", null=True, blank=True)
    is_pinned = models.BooleanField(default=False)
    expires_on = models.DateField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="notices")

    class Meta:
        ordering = ["-is_pinned", "-id"]

    def __str__(self):
        return self.title
