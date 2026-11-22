"""Общие данные навигации для всех страниц проекта."""

from purchases.models import Purchase


def platform_context(request):
    """Передать название и актуальное число покупок в общий шаблон."""
    return {"site_name": "Совместные покупки",
            "purchases_count": Purchase.objects.count()}
