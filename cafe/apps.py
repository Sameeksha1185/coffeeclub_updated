from django.apps import AppConfig


class CafeConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "cafe"
    verbose_name = "Coffee Club"

    def ready(self):
        from . import signals  # noqa: F401
