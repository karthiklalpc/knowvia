"""App configuration for Knowvia learning domain models and APIs."""

from django.apps import AppConfig


class LearningConfig(AppConfig):
    """Registers the learning Django app and its display label."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.learning"
    verbose_name = "Knowvia Learning Platform"
