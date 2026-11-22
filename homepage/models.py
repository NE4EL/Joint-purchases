"""Пользователь предметной области, не учётная запись Django Admin."""

from django.db import models


class User(models.Model):
    """Участник платформы совместных покупок."""

    name = models.CharField("Имя", max_length=150)
    email = models.EmailField("Электронная почта")

    class Meta:
        """Параметры отображения и проверки модели."""

        verbose_name = "Участник платформы"
        verbose_name_plural = "Участники платформы"
        ordering = ("name", "pk")

    def __str__(self):
        """Вернуть понятное название объекта."""
        return f"{self.name} ({self.email})"
