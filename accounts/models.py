"""Пользователь Django; прежняя таблица авторизации сохранена."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь платформы с авторизацией, группами и разрешениями."""

    name = models.CharField("Имя", max_length=150, blank=True)

    class Meta:
        """Повторно использовать существующие учётные записи auth_user."""

        db_table = "auth_user"
        verbose_name = "Учётная запись"
        verbose_name_plural = "Учётные записи"

    def __str__(self):
        """Показывать понятное имя пользователя."""
        return self.name or self.get_full_name() or self.username
