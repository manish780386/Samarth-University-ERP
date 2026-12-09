from django.apps import apps
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from apps.accounts.models import User

if not admin.site.is_registered(User):
    admin.site.register(User, UserAdmin)

for model in apps.get_models():
    if model._meta.app_label in ("auth", "contenttypes", "sessions", "admin"):
        continue
    if not admin.site.is_registered(model):
        admin.site.register(model)
