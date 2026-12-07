"""Регистрация и редактирование разрешённых полей учётной записи."""

from django import forms
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm
from django.core.exceptions import ValidationError

from homepage.form_utils import BootstrapFormMixin
from .models import User


class LoginForm(BootstrapFormMixin, AuthenticationForm):
    """Стандартная проверка пароля Django с оформлением проекта."""


class EmailValidationMixin:
    """Отклонять повторную регистрацию адреса без учёта регистра."""

    def clean_email(self):
        """Нормализовать адрес и проверить его среди других аккаунтов."""
        email = self.cleaned_data["email"].strip().lower()
        users = User.objects.filter(email__iexact=email)
        if self.instance.pk:
            users = users.exclude(pk=self.instance.pk)
        if users.exists():
            raise ValidationError("Этот email уже используется.")
        return email


class RegistrationForm(
    BootstrapFormMixin,
    EmailValidationMixin,
    UserCreationForm,
):
    """Безопасное создание пользователя с хешированием пароля."""

    email = forms.EmailField(label="Электронная почта", required=True)
    name = forms.CharField(label="Имя", max_length=150)

    class Meta:
        """Не разрешать ввод флагов staff, superuser и разрешений."""

        model = User
        fields = ("username", "name", "email")

    def clean_name(self):
        """Убрать лишние пробелы в отображаемом имени."""
        return " ".join(self.cleaned_data["name"].split())


class ProfileForm(BootstrapFormMixin, EmailValidationMixin, forms.ModelForm):
    """Редактировать только имя и email своего аккаунта."""

    email = forms.EmailField(label="Электронная почта", required=True)
    name = forms.CharField(label="Имя", max_length=150)

    class Meta:
        """Пароль и административные признаки не входят в профиль."""

        model = User
        fields = ("name", "email")
