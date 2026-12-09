from celery import shared_task
from django.conf import settings
from django.core.mail import EmailMessage


@shared_task
def send_notification_email(emails, subject, body):
    for i in range(0, len(emails), 50):  # BCC in batches
        EmailMessage(subject, body or subject, settings.DEFAULT_FROM_EMAIL, bcc=emails[i : i + 50]).send(fail_silently=True)
