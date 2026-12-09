from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Book(BaseModel):
    isbn = models.CharField(max_length=20, unique=True)
    title = models.CharField(max_length=250)
    author = models.CharField(max_length=200)
    publisher = models.CharField(max_length=150, blank=True)
    category = models.CharField(max_length=80, blank=True)
    year = models.PositiveSmallIntegerField(null=True, blank=True)
    copies_total = models.PositiveSmallIntegerField(default=1)
    copies_available = models.PositiveSmallIntegerField(default=1)
    shelf_location = models.CharField(max_length=40, blank=True)

    class Meta:
        ordering = ["title"]

    def __str__(self):
        return f"{self.title} - {self.author}"


class BookIssue(BaseModel):
    STATUS = [("ISSUED", "Issued"), ("RETURNED", "Returned"), ("LOST", "Lost")]
    book = models.ForeignKey(Book, on_delete=models.PROTECT, related_name="issues")
    member = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="book_issues")
    issued_on = models.DateField()
    due_on = models.DateField()
    returned_on = models.DateField(null=True, blank=True)
    fine_amount = models.DecimalField(max_digits=8, decimal_places=2, default=0)
    fine_paid = models.BooleanField(default=False)
    status = models.CharField(max_length=10, choices=STATUS, default="ISSUED")
    issued_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.book.title} -> {self.member.username}"
