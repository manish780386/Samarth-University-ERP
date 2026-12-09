import logging

logger = logging.getLogger(__name__)


def audit(request, action, obj, changes=None):
    try:
        from apps.accounts.models import AuditLog

        ip = (request.META.get("HTTP_X_FORWARDED_FOR", "").split(",")[0].strip()) or request.META.get("REMOTE_ADDR")
        AuditLog.objects.create(
            user=request.user if request.user.is_authenticated else None,
            action=action,
            model=obj.__class__.__name__,
            object_id=str(obj.pk),
            object_repr=str(obj)[:200],
            changes=changes or {},
            ip_address=ip or None,
        )
    except Exception:  # auditing must never break a request
        logger.exception("audit failed")
