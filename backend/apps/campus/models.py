from django.conf import settings
from django.db import models

from apps.core.models import BaseModel


class Hostel(BaseModel):
    TYPES = [("BOYS", "Boys"), ("GIRLS", "Girls")]
    name = models.CharField(max_length=80, unique=True)
    hostel_type = models.CharField(max_length=6, choices=TYPES)
    warden = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")

    def __str__(self):
        return self.name


class HostelRoom(BaseModel):
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="rooms")
    number = models.CharField(max_length=10)
    floor = models.PositiveSmallIntegerField(default=0)
    capacity = models.PositiveSmallIntegerField(default=2)

    class Meta:
        unique_together = [("hostel", "number")]
        ordering = ["hostel", "number"]

    def __str__(self):
        return f"{self.hostel.name} #{self.number}"


class HostelAllocation(BaseModel):
    STATUS = [("ACTIVE", "Active"), ("VACATED", "Vacated")]
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="hostel_allocations")
    room = models.ForeignKey(HostelRoom, on_delete=models.PROTECT, related_name="allocations")
    from_date = models.DateField()
    to_date = models.DateField(null=True, blank=True)
    status = models.CharField(max_length=8, choices=STATUS, default="ACTIVE")

    def __str__(self):
        return f"{self.student.enrollment_no} in {self.room}"


class MessMenu(BaseModel):
    MEALS = [("BREAKFAST", "Breakfast"), ("LUNCH", "Lunch"), ("SNACKS", "Snacks"), ("DINNER", "Dinner")]
    hostel = models.ForeignKey(Hostel, on_delete=models.CASCADE, related_name="menu")
    day = models.PositiveSmallIntegerField(choices=[(0, "Monday"), (1, "Tuesday"), (2, "Wednesday"), (3, "Thursday"), (4, "Friday"), (5, "Saturday"), (6, "Sunday")])
    meal = models.CharField(max_length=10, choices=MEALS)
    items = models.CharField(max_length=250)

    class Meta:
        unique_together = [("hostel", "day", "meal")]
        ordering = ["hostel", "day", "id"]

    def __str__(self):
        return f"{self.hostel.name} {self.get_day_display()} {self.meal}"


class TransportRoute(BaseModel):
    name = models.CharField(max_length=80, unique=True)
    vehicle_no = models.CharField(max_length=20, blank=True)
    driver_name = models.CharField(max_length=80, blank=True)
    driver_phone = models.CharField(max_length=20, blank=True)
    capacity = models.PositiveSmallIntegerField(default=40)
    fare_per_semester = models.DecimalField(max_digits=8, decimal_places=2, default=0)

    def __str__(self):
        return self.name


class RouteStop(BaseModel):
    route = models.ForeignKey(TransportRoute, on_delete=models.CASCADE, related_name="stops")
    name = models.CharField(max_length=100)
    pickup_time = models.TimeField()
    order = models.PositiveSmallIntegerField(default=1)

    class Meta:
        ordering = ["route", "order"]

    def __str__(self):
        return f"{self.route.name}: {self.name}"


class TransportAllocation(BaseModel):
    student = models.ForeignKey("people.StudentProfile", on_delete=models.CASCADE, related_name="transport")
    route = models.ForeignKey(TransportRoute, on_delete=models.PROTECT, related_name="allocations")
    stop = models.ForeignKey(RouteStop, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return f"{self.student.enrollment_no} on {self.route.name}"
