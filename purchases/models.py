"""Модели совместных покупок."""

from django.db import models


class Purchase(models.Model):
    """Совместная покупка товара."""

    product = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    min_participants = models.PositiveIntegerField()
    max_participants = models.PositiveIntegerField()

    class Meta:
        db_table = "purchases"
        ordering = ("product", "id")

    def __str__(self) -> str:
        return self.product
