"""Связи участников с покупками и повторно используемые выборки."""

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models


class ParticipationQuerySet(models.QuerySet):
    """Выборки по состоянию участия."""

    def active(self):
        """Выбрать активные участия."""
        return self.filter(status="active")

    def cancelled(self):
        """Выбрать отменённые участия."""
        return self.exclude(status__in=("active", "completed"))

    def with_related(self):
        """Загрузить покупку и пользователя одним запросом."""
        return self.select_related("purchase", "user")


class Participation(models.Model):
    """Участие в покупке; отмена сохраняет историю."""

    purchase = models.ForeignKey(
        "purchases.Purchase", on_delete=models.PROTECT,
        related_name="participations", verbose_name="Покупка",
    )
    user = models.ForeignKey(
        "homepage.User", on_delete=models.PROTECT,
        related_name="participations", verbose_name="Участник",
    )

    class Status(models.TextChoices):
        """Состояние участия, сохраняемое без удаления записи."""

        ACTIVE = "active", "Активно"
        CANCELLED = "cancelled", "Отменено"
        COMPLETED = "completed", "Завершено"

    status = models.CharField(
        "Статус", max_length=12, choices=Status.choices, default=Status.ACTIVE,
    )

    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True,
        blank=True, related_name="created_participations",
        verbose_name="Владелец записи",
    )

    quantity234 = models.PositiveIntegerField(
        "Количество", default=1,
    )

    objects = ParticipationQuerySet.as_manager()

    class Meta:
        """Параметры отображения и проверки модели."""

        verbose_name = "Участие"
        verbose_name_plural = "Участия"
        ordering = ("pk",)
        permissions = [("view_all_participations", "Просмотр всех участий")]

    def __str__(self):
        """Вернуть понятное название объекта."""
        return f"{self.user.name} — {self.purchase.product}"

    @property
    def product(self):
        """Совместимость с шаблонами ПР7."""
        return self.purchase.product

    @property
    def user_name(self):
        """Имя пользователя для шаблонов."""
        return self.user.name

    def clean(self):
        """Не допускать нового активного участия в заполненной покупке."""
        super().clean()
        if self.status == self.Status.ACTIVE and self.purchase_id:
            occupied = self.purchase.participations.active().exclude(
                pk=self.pk,
            ).count()
            if occupied >= self.purchase.max_participants:
                raise ValidationError({"purchase": "В покупке нет мест."})

    @property
    def is_cancelled(self):
        """Совместимость чтения статуса в старых шаблонах."""
        return self.status == self.Status.CANCELLED
