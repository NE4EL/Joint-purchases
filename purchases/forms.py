"""Поля, валидация и виджеты форм каталога закупок."""

from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError

from homepage.form_utils import BootstrapFormMixin
from .models import Purchase


class PurchaseForm(BootstrapFormMixin, forms.ModelForm):
    """Проверить название, лимиты и изображение до сохранения покупки."""

    class Meta:
        """Ограничить набор доступных пользователю полей."""

        model = Purchase
        fields = (
            "product", "price", "min_participants", "max_participants",
            "image",
        )
        help_texts = {"image": "JPEG, PNG или WebP, не больше 3 МБ."}
        widgets = {"price": forms.NumberInput(attrs={"step": "0.01"})}

    def clean_product(self):
        """Убрать повторные пробелы и отклонить слишком короткое название."""
        value = " ".join(self.cleaned_data["product"].split())
        if len(value) < 2:
            raise ValidationError(
                "Название должно содержать минимум 2 символа.",
            )
        return value

    def clean_image(self):
        """Ограничить размер проверенного ImageField изображения."""
        image = self.cleaned_data.get("image")
        if image and image.size > 3 * 1024 * 1024:
            raise ValidationError("Изображение должно быть не больше 3 МБ.")
        return image

    def clean(self):
        """Проверить взаимосвязанные лимиты через очищенные данные."""
        data = super().clean()
        minimum, maximum = data.get("min_participants"), data.get(
            "max_participants",
        )
        if minimum is not None and maximum is not None and minimum > maximum:
            raise ValidationError(
                "Минимум участников не может быть выше максимума.",
            )
        return data


class BudgetForm(BootstrapFormMixin, forms.Form):
    """Безопасная фильтрация каталога через GET."""

    max_price = forms.DecimalField(
        label="Максимальная цена, руб.", min_value=Decimal("0"),
        max_value=Decimal("9999999999"), max_digits=12, decimal_places=2,
        required=False, widget=forms.NumberInput(attrs={"step": "0.01"}),
    )
