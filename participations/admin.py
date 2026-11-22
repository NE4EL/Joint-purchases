"""Управление участиями и массовые переходы состояний."""

from django.contrib import admin

from .models import Participation


class ParticipationInline(admin.TabularInline):
    """История участий в карточке покупки или участника."""

    model = Participation
    fields = ("purchase", "user", "status")
    readonly_fields = fields
    extra = 0
    can_delete = False
    show_change_link = True

    def has_add_permission(self, request, obj=None):
        """Новые участия проходят проверку основной формы."""
        return False


@admin.register(Participation)
class ParticipationAdmin(admin.ModelAdmin):
    """Связанные поля, фильтры, поиск и действия без удаления истории."""

    list_display = ("id", "purchase", "user", "status")
    list_display_links = ("id", "purchase")
    search_fields = ("purchase__product", "user__name", "user__email")
    list_filter = ("status", "purchase")
    ordering = ("-pk",)
    list_per_page = 10
    list_select_related = ("purchase", "user")
    readonly_fields = ("id",)
    autocomplete_fields = ("purchase", "user")
    actions = ("cancel_selected", "complete_selected")

    @admin.action(description="Отменить выбранные участия")
    def cancel_selected(self, request, queryset):
        """Освободить места, сохранив историю."""
        total = queryset.active().update(status=Participation.Status.CANCELLED)
        self.message_user(request, f"Отменено участий: {total}")

    @admin.action(description="Завершить выбранные участия")
    def complete_selected(self, request, queryset):
        """Завершить только активные записи."""
        total = queryset.active().update(status=Participation.Status.COMPLETED)
        self.message_user(request, f"Завершено участий: {total}")
