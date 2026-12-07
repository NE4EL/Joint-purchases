"""Встроенные механизмы Django для входа, выхода и управления паролями."""

from django.contrib.auth import views as auth
from django.urls import path, reverse_lazy

from . import views
from .forms import LoginForm

app_name = "accounts"
urlpatterns = [
    path(
        "login/",
        auth.LoginView.as_view(
            template_name="accounts/form.html",
            authentication_form=LoginForm,
            extra_context={"title": "Вход"},
        ),
        name="login",
    ),
    path("logout/", auth.LogoutView.as_view(), name="logout"),
    path("register/", views.RegisterView.as_view(), name="register"),
    path(
        "register/done/",
        views.RegisterDoneView.as_view(),
        name="register_done",
    ),
    path("profile/", views.ProfileView.as_view(), name="profile"),
    path(
        "profile/edit/", views.ProfileUpdateView.as_view(),
        name="profile_edit",
    ),
    path(
        "profile/<int:pk>/", views.ProfileView.as_view(),
        name="profile_detail",
    ),
    path(
        "profile/<int:pk>/edit/",
        views.ProfileUpdateView.as_view(),
        name="profile_edit_by_id",
    ),
    path(
        "password/change/",
        auth.PasswordChangeView.as_view(
            template_name="accounts/form.html",
            success_url=reverse_lazy("accounts:password_change_done"),
            extra_context={"title": "Смена пароля"},
        ),
        name="password_change",
    ),
    path(
        "password/change/done/",
        auth.PasswordChangeDoneView.as_view(
            template_name="accounts/done.html",
            extra_context={"title": "Пароль изменён"},
        ),
        name="password_change_done",
    ),
    path(
        "password/reset/",
        auth.PasswordResetView.as_view(
            template_name="accounts/form.html",
            email_template_name="accounts/reset_email.txt",
            subject_template_name="accounts/reset_subject.txt",
            success_url=reverse_lazy("accounts:password_reset_done"),
            extra_context={"title": "Восстановление пароля"},
        ),
        name="password_reset",
    ),
    path(
        "password/reset/done/",
        auth.PasswordResetDoneView.as_view(
            template_name="accounts/done.html",
            extra_context={
                "title": "Запрос обработан",
                "notice": "Если подходящий аккаунт найден, инструкции "
                "записаны в локальное письмо.",
            },
        ),
        name="password_reset_done",
    ),
    path(
        "password/reset/<uidb64>/<token>/",
        auth.PasswordResetConfirmView.as_view(
            template_name="accounts/form.html",
            success_url=reverse_lazy("accounts:password_reset_complete"),
            extra_context={"title": "Новый пароль"},
        ),
        name="password_reset_confirm",
    ),
    path(
        "password/reset/complete/",
        auth.PasswordResetCompleteView.as_view(
            template_name="accounts/done.html",
            extra_context={"title": "Восстановление завершено"},
        ),
        name="password_reset_complete",
    ),
]
