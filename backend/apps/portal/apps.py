"""App configuration for the Knowvia web portal."""

from django.apps import AppConfig


class PortalConfig(AppConfig):
    """Registers the portal Django app."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.portal"
    verbose_name = "Knowvia Web Portal"
