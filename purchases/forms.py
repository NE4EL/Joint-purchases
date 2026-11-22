"""Проверка входных данных покупки средствами ModelForm."""

from django import forms

from .models import Purchase


class PurchaseForm(forms.ModelForm):
    """Валидация полей и ограничений модели до записи в БД."""

    class Meta:
        """Параметры отображения и проверки модели."""

        model = Purchase
        fields = ("product", "price", "min_participants", "max_participants")
