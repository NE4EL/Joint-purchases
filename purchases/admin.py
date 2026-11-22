"""Настройка каталога закупок в административной панели."""

from django.contrib import admin

from participations.admin import ParticipationInline
from .models import Purchase


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    """Поиск, фильтр масштаба, быстрое редактирование цены и история."""

    list_display = (
        "id", "product", "price", "min_participants", "max_participants",
        "is_large", "participants_count",
    )
    list_display_links = ("id", "product")
    list_editable = ("price",)
    search_fields = ("product",)
    list_filter = ("is_large",)
    ordering = ("product", "pk")
    list_per_page = 10
    readonly_fields = ("id", "slug", "is_large")
    inlines = (ParticipationInline,)

    def get_queryset(self, request):
        """Один запрос для подсчётов всего списка."""
        return super().get_queryset(request).with_participants()

    @admin.display(description="Активных", ordering="participants_count")
    def participants_count(self, obj):
        """Отобразить рассчитанное аннотацией число."""
        return obj.participants_count
