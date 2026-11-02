"""Модель пользователей проекта совместных покупок."""

from django.db import models


class User(models.Model):
    """Пользователь, участвующий в совместных покупках."""

    name = models.CharField(max_length=150)
    email = models.EmailField(max_length=254)

    class Meta:
        db_table = "users"
        ordering = ("name", "id")

    def __str__(self) -> str:
        return self.name
