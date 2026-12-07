"""GET-фильтры и ModelForm создания и редактирования участия."""

from django import forms

from homepage.form_utils import BootstrapFormMixin
from homepage.models import User
from purchases.models import Purchase
from .models import Participation

ORDERING = {
    "id": ("pk",),
    "-id": ("-pk",),
    "product": ("purchase__product", "user__name", "pk"),
    "user": ("user__name", "pk"),
}


class ParticipationFilterForm(BootstrapFormMixin, forms.Form):
    """Проверить GET-параметры до применения фильтров ORM."""

    q = forms.CharField(
        label="Товар, имя или email",
        max_length=200,
        required=False,
        help_text="Поиск по названию товара, имени и почте участника.",
    )
    status = forms.ChoiceField(
        label="Статус",
        required=False,
        choices=[("", "Все статусы"), *Participation.Status.choices],
    )
    purchase = forms.ModelChoiceField(
        label="Покупка",
        queryset=Purchase.objects.all(),
        required=False,
        empty_label="Все покупки",
    )
    user = forms.ModelChoiceField(
        label="Участник",
        queryset=User.objects.all(),
        required=False,
        empty_label="Все участники",
    )
    sort = forms.ChoiceField(
        label="Сортировка",
        required=False,
        choices=[
            ("id", "Сначала ранние"),
            ("-id", "Сначала новые"),
            ("product", "По товару"),
            ("user", "По участнику"),
        ],
    )

    def __init__(self, *args, actor=None, **kwargs):
        """Не предлагать обычному пользователю чужие профили в фильтре."""
        super().__init__(*args, **kwargs)
        if actor is not None:
            from .access import can_view_all

            if not can_view_all(actor):
                self.fields["user"].queryset = User.objects.filter(
                    account=actor,
                )

    def clean_q(self):
        """Нормализовать пробелы перед поиском."""
        return " ".join(self.cleaned_data["q"].split())


class ParticipationForm(BootstrapFormMixin, forms.ModelForm):
    """Статус и служебные поля пользователь не может подменить POST-ом."""

    class Meta:
        """Разрешить выбор покупки и пользователя; остальное хранит модель."""

        model = Participation
        fields = ("purchase",)
        help_texts = {
            "purchase": "Нужно свободное место. Отменённые и завершённые "
            "участия места не занимают.",
            "user": "Выберите участника платформы.",
        }
