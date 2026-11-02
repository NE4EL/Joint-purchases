"""Модель участия пользователя в совместной покупке."""

from django.db import models

from purchases.models import Purchase


class Participation(models.Model):
    """Связь пользователя с покупкой и её состояние."""

    purchase = models.ForeignKey(
        Purchase,
        on_delete=models.PROTECT,
        related_name="participations",
    )
    user = models.ForeignKey(
        "users.User",
        on_delete=models.PROTECT,
        related_name="participations",
    )
    is_cancelled = models.BooleanField(default=False)

    class Meta:
        db_table = "participations"
        ordering = ("id",)

    def __str__(self) -> str:
        return f"{self.user} — {self.purchase}"
