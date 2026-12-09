from rest_framework.exceptions import ValidationError

from apps.core.roles import ADMIN, STUDENT, WARDEN
from apps.core.viewsets import BaseViewSet

from .models import Hostel, HostelAllocation, HostelRoom, MessMenu, RouteStop, TransportAllocation, TransportRoute


class HostelViewSet(BaseViewSet):
    queryset = Hostel.objects.all()
    write_roles = [ADMIN, WARDEN]


class HostelRoomViewSet(BaseViewSet):
    queryset = HostelRoom.objects.all()
    write_roles = [ADMIN, WARDEN]
    ordering = ("hostel", "number")


class HostelAllocationViewSet(BaseViewSet):
    queryset = HostelAllocation.objects.all()
    write_roles = [ADMIN, WARDEN]
    student_path = "student"
    select = ("student__user", "room__hostel")

    def perform_create(self, serializer):
        room, student = serializer.validated_data["room"], serializer.validated_data["student"]
        if HostelAllocation.objects.filter(room=room, status="ACTIVE").count() >= room.capacity:
            raise ValidationError({"room": "This room is full."})
        if HostelAllocation.objects.filter(student=student, status="ACTIVE").exists():
            raise ValidationError({"student": "Student already has an active hostel room."})
        super().perform_create(serializer)


class MessMenuViewSet(BaseViewSet):
    queryset = MessMenu.objects.all()
    write_roles = [ADMIN, WARDEN]
    ordering = ("hostel", "day", "id")


class TransportRouteViewSet(BaseViewSet):
    queryset = TransportRoute.objects.all()
    write_roles = [ADMIN]


class RouteStopViewSet(BaseViewSet):
    queryset = RouteStop.objects.all()
    write_roles = [ADMIN]
    ordering = ("route", "order")


class TransportAllocationViewSet(BaseViewSet):
    queryset = TransportAllocation.objects.all()
    write_roles = [ADMIN]
    student_path = "student"
    select = ("student__user", "route")

    def perform_create(self, serializer):
        route = serializer.validated_data["route"]
        if TransportAllocation.objects.filter(route=route, is_active=True).count() >= route.capacity:
            raise ValidationError({"route": "This vehicle is full."})
        super().perform_create(serializer)
