from django.apps import AppConfig


class InteractiveConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "interactive"
    verbose_name = "بافق‌فردا تعاملی"

    def ready(self):
        from . import signals  # noqa: F401
