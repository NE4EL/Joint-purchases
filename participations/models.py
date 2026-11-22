"""Связи участников с покупками и повторно используемые выборки."""

from django.db import models


class ParticipationQuerySet(models.QuerySet):
    """Выборки по состоянию участия."""

    def active(self):
        """Выбрать активные участия."""
        return self.filter(is_cancelled=False)

    def cancelled(self):
        """Выбрать отменённые участия."""
        return self.exclude(is_cancelled=False)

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
    is_cancelled = models.BooleanField("Отменено", default=False)
    objects = ParticipationQuerySet.as_manager()

    class Meta:
        """Параметры отображения и проверки модели."""

        verbose_name = "Участие"
        verbose_name_plural = "Участия"
        ordering = ("pk",)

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
