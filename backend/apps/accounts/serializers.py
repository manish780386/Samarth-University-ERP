from django.conf import settings
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from apps.core.serializers import BaseSerializer
from apps.core.utils import faculty_of, student_of

from .models import AuditLog, User


class UserSerializer(BaseSerializer):
    password = serializers.CharField(write_only=True, required=False, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email", "role", "department", "phone", "is_active", "password", "last_login", "date_joined"]
        read_only_fields = ["last_login", "date_joined"]

    def create(self, validated):
        pwd = validated.pop("password", None) or settings.DEFAULT_NEW_USER_PASSWORD
        user = User(**validated)
        user.set_password(pwd)
        user.save()
        return user

    def update(self, instance, validated):
        pwd = validated.pop("password", None)
        for k, v in validated.items():
            setattr(instance, k, v)
        if pwd:
            instance.set_password(pwd)
        instance.save()
        return instance


class MeSerializer(serializers.ModelSerializer):
    full_name = serializers.CharField(source="get_full_name", read_only=True)
    department_label = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "full_name", "email", "role", "department", "department_label", "phone"]
        read_only_fields = ["username", "role", "department"]

    def get_department_label(self, u):
        return str(u.department) if u.department_id else None

    def to_representation(self, u):
        data = super().to_representation(u)
        sp, fp = student_of(u), faculty_of(u)
        if sp:
            data["student"] = {"id": sp.id, "enrollment_no": sp.enrollment_no, "program": sp.program_id, "program_label": str(sp.program),
                               "batch": sp.batch_id, "section": sp.section_id, "current_semester": sp.current_semester}
        if fp:
            data["faculty"] = {"id": fp.id, "employee_id": fp.employee_id, "designation": fp.designation}
        return data


class LoginSerializer(TokenObtainPairSerializer):
    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["role"] = user.role
        return token

    def validate(self, attrs):
        data = super().validate(attrs)
        data["user"] = MeSerializer(self.user).data
        return data


class AuditLogSerializer(serializers.ModelSerializer):
    user_label = serializers.SerializerMethodField()

    class Meta:
        model = AuditLog
        fields = "__all__"

    def get_user_label(self, o):
        return str(o.user) if o.user_id else "-"
