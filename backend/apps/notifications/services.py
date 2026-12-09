from django.conf import settings

from .models import Notification


def notify(users, title, message="", link="", category="GENERAL"):
    users = [u for u in users if u]
    if not users:
        return 0
    Notification.objects.bulk_create(
        [Notification(user=u, title=title[:200], message=message, link=link, category=category) for u in users]
    )
    emails = [u.email for u in users if u.email]
    if emails and settings.SEND_EMAIL_NOTIFICATIONS:
        from .tasks import send_notification_email

        send_notification_email.delay(emails, title, message)
    return len(users)
