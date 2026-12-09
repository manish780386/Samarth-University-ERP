from rest_framework.decorators import action
from rest_framework.response import Response

from apps.core.roles import ANY
from apps.core.viewsets import BaseViewSet

from .models import Notification


class NotificationViewSet(BaseViewSet):
    queryset = Notification.objects.all()
    read_roles = ANY
    write_roles = ANY
    http_method_names = ["get", "post", "delete", "head", "options"]

    def scope_queryset(self, qs):  # always own, even for admins
        return qs.filter(user=self.request.user)

    def create(self, request, *args, **kwargs):
        return Response({"detail": "Not allowed."}, status=405)

    @action(detail=True, methods=["post"])
    def mark_read(self, request, pk=None):
        n = self.get_object()
        n.is_read = True
        n.save(update_fields=["is_read"])
        return Response({"ok": True})

    @action(detail=False, methods=["post"])
    def mark_all_read(self, request):
        n = self.get_queryset().filter(is_read=False).update(is_read=True)
        return Response({"updated": n})

    @action(detail=False, methods=["get"])
    def unread_count(self, request):
        return Response({"count": self.get_queryset().filter(is_read=False).count()})
