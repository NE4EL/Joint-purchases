"""Участники платформы в Django Admin."""

from django.contrib import admin

from participations.admin import ParticipationInline
from .models import User


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    """Поиск по имени/email и связанные участия."""

    list_display = ("id", "name", "email")
    list_display_links = ("id", "name")
    search_fields = ("name", "email")
    ordering = ("name", "pk")
    list_per_page = 10
    readonly_fields = ("id",)
    inlines = (ParticipationInline,)


admin.site.site_header = "Совместные покупки — управление"
admin.site.site_title = "Совместные покупки"
admin.site.index_title = "Администрирование платформы"
