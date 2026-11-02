"""Представления раздела совместных покупок на Django ORM."""

from decimal import Decimal, InvalidOperation

from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from .models import Purchase


def purchases(request: HttpRequest) -> HttpResponse:
    """Показать покупки, отсортированные по названию."""
    purchase_list = Purchase.objects.all()
    return render(
        request,
        "purchases/purchase_list.html",
        {"purchases": purchase_list},
    )


def purchase_detail(
    request: HttpRequest,
    purchase_id: int,
) -> HttpResponse:
    """Показать одну покупку или стандартную страницу 404."""
    purchase = get_object_or_404(Purchase, pk=purchase_id)
    return render(
        request,
        "purchases/purchase_detail.html",
        {"purchase": purchase},
    )


def search(request: HttpRequest) -> HttpResponse:
    """Подобрать покупки по максимальной цене через ORM."""
    raw_max_price = request.GET.get("max_price", "")
    purchase_list = Purchase.objects.none()
    error = ""

    if raw_max_price:
        try:
            limit = Decimal(raw_max_price)
            if not limit.is_finite() or limit < 0:
                raise InvalidOperation
        except (InvalidOperation, ValueError):
            error = "Введите корректную неотрицательную сумму."
        else:
            purchase_list = Purchase.objects.filter(
                price__lte=limit,
            ).order_by("price", "id")

    return render(
        request,
        "purchases/purchase_search.html",
        {
            "purchases": purchase_list,
            "max_price": raw_max_price,
            "error": error,
        },
    )
