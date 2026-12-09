from django.db import models

from apps.core.models import BaseModel

DAYS = [(0, "Monday"), (1, "Tuesday"), (2, "Wednesday"), (3, "Thursday"), (4, "Friday"), (5, "Saturday"), (6, "Sunday")]


class Room(BaseModel):
    TYPES = [("CLASSROOM", "Classroom"), ("LAB", "Lab"), ("SEMINAR", "Seminar hall"), ("AUDITORIUM", "Auditorium")]
    name = models.CharField(max_length=40, unique=True)
    building = models.CharField(max_length=60, blank=True)
    capacity = models.PositiveSmallIntegerField(default=60)
    room_type = models.CharField(max_length=12, choices=TYPES, default="CLASSROOM")

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class TimetableEntry(BaseModel):
    offering = models.ForeignKey("academics.CourseOffering", on_delete=models.CASCADE, related_name="timetable")
    room = models.ForeignKey(Room, null=True, blank=True, on_delete=models.SET_NULL, related_name="entries")
    day = models.PositiveSmallIntegerField(choices=DAYS)
    start_time = models.TimeField()
    end_time = models.TimeField()

    class Meta:
        ordering = ["day", "start_time"]

    def __str__(self):
        return f"{self.offering} {self.get_day_display()} {self.start_time:%H:%M}"
