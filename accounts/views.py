"""Регистрация, профиль и стандартные представления аутентификации."""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView,
    DetailView,
    TemplateView,
    UpdateView,
)

from homepage.mixins import DataMixin
from homepage.models import User as Participant
from .forms import ProfileForm, RegistrationForm
from .models import User


class RegisterView(DataMixin, CreateView):
    """Создать аккаунт и связанный профиль в одной транзакции."""

    form_class = RegistrationForm
    template_name = "accounts/form.html"
    success_url = reverse_lazy("accounts:register_done")
    title = "Регистрация"

    @transaction.atomic
    def form_valid(self, form):
        """Хешировать пароль и не принимать роль из POST."""
        response = super().form_valid(form)
        Participant.objects.create(
            account=self.object,
            name=self.object.name,
            email=self.object.email,
        )
        return response


class RegisterDoneView(DataMixin, TemplateView):
    """Отдельная страница завершения регистрации."""

    template_name = "accounts/register_done.html"
    title = "Регистрация завершена"


class OwnProfileMixin(LoginRequiredMixin, DataMixin):
    """Даже при подмене ID доступен только собственный профиль."""

    model = User

    def get_queryset(self):
        """Не раскрывать чужие профили, в том числе администратору сайта."""
        return User.objects.filter(pk=self.request.user.pk)

    def get_object(self, queryset=None):
        """Использовать текущий ID, если числовой маршрут не передан."""
        self.kwargs.setdefault("pk", self.request.user.pk)
        return super().get_object(queryset)


class ProfileView(OwnProfileMixin, DetailView):
    """Просмотр профиля текущего пользователя."""

    context_object_name = "profile"
    template_name = "accounts/profile.html"
    title = "Мой профиль"


class ProfileUpdateView(OwnProfileMixin, UpdateView):
    """Синхронизировать разрешённые сведения с профилем участника."""

    form_class = ProfileForm
    template_name = "accounts/form.html"
    success_url = reverse_lazy("accounts:profile")
    title = "Редактирование профиля"

    @transaction.atomic
    def form_valid(self, form):
        """Сохранить имя и email, не принимая привилегии из формы."""
        response = super().form_valid(form)
        Participant.objects.update_or_create(
            account=self.object,
            defaults={
                "name": self.object.name,
                "email": self.object.email,
            },
        )
        messages.success(self.request, "Профиль обновлён.")
        return response
