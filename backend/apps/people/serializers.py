from django.conf import settings
from django.db import transaction
from rest_framework import serializers

from apps.accounts.models import User
from apps.core.roles import FACULTY, STUDENT
from apps.core.serializers import BaseSerializer

from .models import FacultyProfile, StudentProfile


class _UserBackedSerializer(BaseSerializer):
    """Creates / updates the login account together with the profile."""

    first_name = serializers.CharField(write_only=True, required=False)
    last_name = serializers.CharField(write_only=True, required=False, allow_blank=True)
    email = serializers.EmailField(write_only=True, required=False, allow_blank=True)
    phone = serializers.CharField(write_only=True, required=False, allow_blank=True)
    password = serializers.CharField(write_only=True, required=False)
    name = serializers.CharField(source="user.get_full_name", read_only=True)
    user_email = serializers.CharField(source="user.email", read_only=True)
    user_phone = serializers.CharField(source="user.phone", read_only=True)

    role = None
    key_field = None
    USER_KEYS = ("first_name", "last_name", "email", "phone", "password")

    def validate(self, attrs):
        if not self.instance and not attrs.get("first_name"):
            raise serializers.ValidationError({"first_name": "First name is required."})
        return attrs

    def _split(self, validated):
        return {k: validated.pop(k) for k in self.USER_KEYS if k in validated}

    def user_department(self, validated):
        return None

    @transaction.atomic
    def create(self, validated):
        ud = self._split(validated)
        user = User(username=validated[self.key_field], first_name=ud.get("first_name", ""), last_name=ud.get("last_name", ""),
                    email=ud.get("email", ""), phone=ud.get("phone", ""), role=self.role, department=self.user_department(validated))
        user.set_password(ud.get("password") or settings.DEFAULT_NEW_USER_PASSWORD)
        user.save()
        return self.Meta.model.objects.create(user=user, **validated)

    @transaction.atomic
    def update(self, instance, validated):
        ud = self._split(validated)
        user = instance.user
        for k in ("first_name", "last_name", "email", "phone"):
            if k in ud:
                setattr(user, k, ud[k])
        if ud.get("password"):
            user.set_password(ud["password"])
        user.department = self.user_department(validated) or user.department
        user.save()
        for k, v in validated.items():
            setattr(instance, k, v)
        instance.save()
        return instance


class StudentSerializer(_UserBackedSerializer):
    role = STUDENT
    key_field = "enrollment_no"

    class Meta:
        model = StudentProfile
        exclude = ("is_deleted", "deleted_at")
        read_only_fields = ("user",)

    def user_department(self, validated):
        p = validated.get("program") or (self.instance.program if self.instance else None)
        return p.department if p else None


class FacultySerializer(_UserBackedSerializer):
    role = FACULTY
    key_field = "employee_id"

    class Meta:
        model = FacultyProfile
        exclude = ("is_deleted", "deleted_at")
        read_only_fields = ("user",)

    def user_department(self, validated):
        return validated.get("department") or (self.instance.department if self.instance else None)
