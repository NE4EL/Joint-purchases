"""Управление пользовательской моделью на базе стандартного UserAdmin."""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class AccountAdmin(UserAdmin):
    """Хеши паролей, группы, разрешения и дополнительное имя."""

    list_display = ("id", "username", "name", "email", "is_staff", "is_active")
    search_fields = ("username", "name", "email")
    fieldsets = UserAdmin.fieldsets + (("Профиль", {"fields": ("name",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("Профиль", {"fields": ("name", "email")}),
    )
