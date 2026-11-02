"""Регистрация совместных покупок в административной панели."""

from django.contrib import admin

from .models import Purchase


@admin.register(Purchase)
class PurchaseAdmin(admin.ModelAdmin):
    """Настройки списка покупок и поиска в Django admin."""

    list_display = (
        "id",
        "product",
        "price",
        "min_participants",
        "max_participants",
    )
    search_fields = ("product",)
    ordering = ("product", "id")
