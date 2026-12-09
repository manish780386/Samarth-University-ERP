from rest_framework import serializers
from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.roles import ADMIN, ANY, HOD, STUDENT
from apps.core.serializers import BaseSerializer
from apps.core.utils import student_of
from apps.core.viewsets import BaseViewSet

from .models import Room, TimetableEntry


class EntrySerializer(BaseSerializer):
    class Meta:
        model = TimetableEntry
        exclude = ("is_deleted", "deleted_at")

    def validate(self, attrs):
        inst = self.instance
        g = lambda k: attrs.get(k, getattr(inst, k, None))  # noqa: E731
        offering, room, day, st, en = g("offering"), g("room"), g("day"), g("start_time"), g("end_time")
        if st >= en:
            raise serializers.ValidationError({"end_time": "End time must be after start time."})
        clash = TimetableEntry.objects.filter(day=day, start_time__lt=en, end_time__gt=st)
        if inst:
            clash = clash.exclude(pk=inst.pk)
        if room and clash.filter(room=room).exists():
            raise serializers.ValidationError({"room": "This room is already booked at that time."})
        if offering.faculty_id and clash.filter(offering__faculty_id=offering.faculty_id).exists():
            raise serializers.ValidationError({"offering": "This faculty member already has a class at that time."})
        if clash.filter(offering__section=offering.section).exists():
            raise serializers.ValidationError({"offering": "This section already has a class at that time."})
        return attrs


class RoomViewSet(BaseViewSet):
    queryset = Room.objects.all()
    write_roles = [ADMIN, HOD]
    ordering = ("name",)


class TimetableViewSet(BaseViewSet):
    queryset = TimetableEntry.objects.all()
    serializer_class = EntrySerializer
    write_roles = [ADMIN, HOD]
    ordering = ("day", "start_time")
    select = ("offering__subject", "offering__section__batch__program", "offering__faculty")
    action_roles = {"mine": ANY}

    @action(detail=False, methods=["get"])
    def mine(self, request):
        u = request.user
        qs = TimetableEntry.objects.select_related("offering__subject", "offering__section__batch__program", "offering__faculty", "room")
        if u.role == STUDENT:
            sp = student_of(u)
            qs = qs.filter(offering__enrollments__student=sp, offering__semester__is_current=True) if sp else qs.none()
        else:
            qs = qs.filter(offering__faculty=u, offering__semester__is_current=True)
        rows = [{"id": e.id, "day": e.day, "start_time": e.start_time.strftime("%H:%M"), "end_time": e.end_time.strftime("%H:%M"),
                 "subject": e.offering.subject.name, "code": e.offering.subject.code, "section": str(e.offering.section),
                 "faculty": e.offering.faculty.get_full_name() if e.offering.faculty else "", "room": e.room.name if e.room else ""}
                for e in qs.distinct().order_by("day", "start_time")]
        return Response(rows)
