"""Совместные покупки и выборки для пользовательских страниц."""

from decimal import Decimal
from uuid import uuid4

from django.core.exceptions import ValidationError
from django.utils.text import slugify

from django.core.validators import FileExtensionValidator, MinValueValidator
from django.db import models
from django.db.models import Count, F, Q
from django.urls import reverse


class PurchaseQuerySet(models.QuerySet):
    """Подсчёт активных участников и доступности покупки."""

    def with_participants(self):
        """Сохранить в выборке также покупки без участий."""
        return self.annotate(participants_count=Count(
            "participations", filter=Q(participations__status="active"),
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
    image = models.ImageField(
        "Изображение товара", upload_to="purchases/%Y/%m/", blank=True,
        validators=[FileExtensionValidator(["jpg", "jpeg", "png", "webp"])],
    )
    slug = models.SlugField(
        "URL-идентификатор", max_length=180, unique=True,
        blank=True, editable=False,
    )
    is_large = models.GeneratedField(
        expression=models.Case(
            models.When(max_participants__gte=10, then=models.Value(True)),
            default=models.Value(False), output_field=models.BooleanField(),
        ),
        output_field=models.BooleanField(), db_persist=True,
        verbose_name="Крупная закупка",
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
        return reverse("purchases:detail_slug", args=[self.slug])

    def save(self, *args, **kwargs):
        """Выдать устойчивый латинский slug, в том числе русскому названию."""
        if not self.slug:
            from .slug import transliterate
            base = slugify(transliterate(self.product))[:160] or "purchase"
            self.slug = f"{base}-{uuid4().hex[:12]}"
        return super().save(*args, **kwargs)

    def clean(self):
        """Лимит нельзя уменьшить ниже числа активных участий."""
        super().clean()
        if self.pk and self.max_participants is not None:
            if self.participations.active().count() > self.max_participants:
                raise ValidationError({
                    "max_participants": "Лимит меньше числа активных участий.",
                })
