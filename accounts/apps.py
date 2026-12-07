"""Конфигурация пользовательской подсистемы."""

from django.apps import AppConfig


class AccountsConfig(AppConfig):
    """Учётные записи платформы на основе механизмов Django."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "Учётные записи"
