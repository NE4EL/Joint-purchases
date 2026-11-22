"""Совместные покупки и выборки для пользовательских страниц."""

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Count, F, Q
from django.urls import reverse


class PurchaseQuerySet(models.QuerySet):
    """Подсчёт активных участников и доступности покупки."""

    def with_participants(self):
        """Сохранить в выборке также покупки без участий."""
        return self.annotate(participants_count=Count(
            "participations", filter=Q(participations__is_cancelled=False),
        )).annotate(free_slots=F("max_participants") - F("participants_count"))

    def available(self):
        """Покупки со свободными местами; отменённые участия не занимают их."""
        return self.with_participants().filter(free_slots__gt=0)


class Purchase(models.Model):
    """Товар, цена и допустимое количество участников закупки."""

    product = models.CharField("Товар", max_length=200)
    price = models.DecimalField(
        "Цена", max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    min_participants = models.PositiveIntegerField(
        "Минимум участников", validators=[MinValueValidator(1)],
    )
    max_participants = models.PositiveIntegerField(
        "Максимум участников", validators=[MinValueValidator(1)],
        help_text="Лимит активных участий; отменённые не учитываются.",
    )
    objects = PurchaseQuerySet.as_manager()

    class Meta:
        """Параметры отображения и проверки модели."""

        verbose_name = "Совместная покупка"
        verbose_name_plural = "Совместные покупки"
        ordering = ("product", "pk")
        constraints = [
            models.CheckConstraint(
                condition=Q(price__gt=0), name="purchase_price_positive",
            ),
            models.CheckConstraint(
                condition=Q(min_participants__gte=1)
                & Q(max_participants__gte=F("min_participants")),
                name="purchase_participant_limits",
            ),
        ]

    def __str__(self):
        """Вернуть понятное название объекта."""
        return self.product

    def get_absolute_url(self):
        """Адрес карточки покупки."""
        return reverse("purchases:detail", args=[self.pk])
