"""Регистрация пользователей проекта в административной панели."""

from django.contrib import admin

from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Настройки списка пользователей и поиска в Django admin."""

    list_display = ("id", "name", "email")
    search_fields = ("name", "email")
    ordering = ("name", "id")
