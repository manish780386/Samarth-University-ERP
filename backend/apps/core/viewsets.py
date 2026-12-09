from django.core.exceptions import FieldError
from django.core.exceptions import ValidationError as DjValidationError
from django.db import transaction
from rest_framework import filters, viewsets
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import BaseFilterBackend

from .audit import audit
from .permissions import RolePermission
from .roles import ADMIN, ANY, FACULTY, HOD, STUDENT
from .serializers import make_serializer

LOOKUPS = {"in", "gte", "lte", "gt", "lt", "icontains", "isnull", "exact", "date", "year", "month"}
RESERVED = {"page", "page_size", "search", "ordering", "format"}


class FieldFilterBackend(BaseFilterBackend):
    """?field=value, ?related__field=value, ?field__in=1,2 ... on any concrete field of the model."""

    def filter_queryset(self, request, queryset, view):
        names = {f.name for f in queryset.model._meta.concrete_fields}
        flt = {}
        for key, val in request.query_params.items():
            if key in RESERVED or "password" in key or "token" in key:
                continue
            parts = key.split("__")
            if parts[0] not in names:
                continue
            if parts[-1] == "in":
                val = [v for v in val.split(",") if v != ""]
            elif parts[-1] == "isnull" or val in ("true", "false"):
                val = val == "true"
            flt[key] = val
        if not flt:
            return queryset
        try:
            return queryset.filter(**flt)
        except (FieldError, ValueError, TypeError, DjValidationError):
            return queryset.none()


class BaseViewSet(viewsets.ModelViewSet):
    permission_classes = [RolePermission]
    filter_backends = [FieldFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    ordering = ("-id",)

    read_roles = ANY
    write_roles = [ADMIN]
    action_roles = {}

    # scoping paths (see scope_queryset)
    student_path = None  # path from row to StudentProfile  -> students see only their own rows
    dept_path = None  # path from row to Department      -> HODs see only their department
    faculty_path = None  # path from row to faculty User     -> faculty see only their own rows
    owner_path = None  # path from row to a User           -> students see only their own rows
    select = ()
    serializer_exclude = ()
    serializer_readonly = ()
    serializer_optional = ()  # fields the server fills in itself

    def get_serializer_class(self):
        if self.serializer_class:
            return self.serializer_class
        return make_serializer(self.queryset.model, self.serializer_exclude, self.serializer_readonly, self.serializer_optional)

    def get_queryset(self):
        qs = super().get_queryset()
        if getattr(self, "swagger_fake_view", False):
            return qs.none()
        fks = [f.name for f in qs.model._meta.fields if f.many_to_one or f.one_to_one]
        if fks or self.select:
            qs = qs.select_related(*fks, *self.select)
        return self.scope_queryset(qs)

    def scope_queryset(self, qs):
        u = self.request.user
        if u.role == ADMIN or u.is_superuser:
            return qs
        if u.role == STUDENT:
            if self.student_path:
                return qs.filter(**{self.student_path + "__user": u})
            if self.owner_path:
                return qs.filter(**{self.owner_path: u})
            return qs
        if u.role == HOD and self.dept_path:
            return qs.filter(**{self.dept_path: u.department_id}) if u.department_id else qs.none()
        if u.role == FACULTY and self.faculty_path:
            return qs.filter(**{self.faculty_path: u})
        return qs

    # ---- writes: atomic, audited, and the saved row must stay inside the caller's scope ----
    def _in_scope(self, obj):
        if not self.get_queryset().filter(pk=obj.pk).exists():
            raise PermissionDenied("You are not allowed to create or change this record.")

    def perform_create(self, serializer):
        with transaction.atomic():
            obj = serializer.save()
            self._in_scope(obj)
        audit(self.request, "CREATE", obj, _changes(serializer))

    def perform_update(self, serializer):
        with transaction.atomic():
            obj = serializer.save()
            self._in_scope(obj)
        audit(self.request, "UPDATE", obj, _changes(serializer))

    def perform_destroy(self, instance):
        audit(self.request, "DELETE", instance)
        if hasattr(instance, "soft_delete"):
            instance.soft_delete()
        else:
            instance.delete()


def _changes(serializer):
    return {k: str(v)[:200] for k, v in serializer.validated_data.items() if "password" not in k and "file" not in k}


def ensure_faculty_owns(user, offering):
    if user.role == FACULTY and offering.faculty_id != user.id:
        raise PermissionDenied("You are not the faculty for this course offering.")
    if user.role == HOD and offering.subject.department_id != user.department_id:
        raise PermissionDenied("This offering belongs to another department.")
