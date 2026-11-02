"""Регистрация участий в административной панели."""

from django.contrib import admin

from .models import Participation


@admin.register(Participation)
class ParticipationAdmin(admin.ModelAdmin):
    """Настройки списка участий и поиска в Django admin."""

    list_display = ("id", "purchase", "user", "is_cancelled")
    list_filter = ("is_cancelled",)
    search_fields = ("purchase__product", "user__name")
    list_select_related = ("purchase", "user")
