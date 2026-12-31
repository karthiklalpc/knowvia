"""App configuration for the Knowvia Student Module."""

from django.apps import AppConfig


class StudentsConfig(AppConfig):
    """Registers the students Django app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.students"
    verbose_name = "Knowvia Student Module"
