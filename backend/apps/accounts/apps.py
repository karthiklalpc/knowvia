"""App configuration for Knowvia accounts management."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Registers the accounts Django app and its display label."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.accounts"
    verbose_name = "Knowvia Accounts & Roles"
