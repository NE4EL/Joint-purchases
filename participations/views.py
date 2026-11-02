"""Представления участий и статистики на Django ORM."""

from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, render

from purchases.models import Purchase
from users.models import User

from .models import Participation


def participations(request: HttpRequest) -> HttpResponse:
    """Вывести участия с фильтрами, сортировкой и пагинацией."""
    query = Participation.objects.select_related("purchase", "user")
    error = ""
    purchase_id = request.GET.get("purchase", "")
    user_id = request.GET.get("user", "")
    status = request.GET.get("status", "all")

    if purchase_id:
        if purchase_id.isdecimal():
            query = query.filter(purchase_id=int(purchase_id))
        else:
            error = "Некорректный идентификатор покупки."
            query = query.none()
    if user_id:
        if user_id.isdecimal():
            query = query.filter(user_id=int(user_id))
        else:
            error = "Некорректный идентификатор пользователя."
            query = query.none()
    if status == "active":
        query = query.filter(is_cancelled=False)
    elif status == "cancelled":
        query = query.filter(is_cancelled=True)
    elif status != "all":
        error = "Некорректное значение статуса."
        query = query.none()

    sort = request.GET.get("sort", "id")
    sort_fields = {
        "id": "id",
        "purchase": "purchase__product",
        "user": "user__name",
        "status": "is_cancelled",
    }
    sort_field = sort_fields.get(sort, "id")
    if sort not in sort_fields:
        sort = "id"
    query = query.order_by(sort_field, "id")

    page_obj = Paginator(query, 5).get_page(request.GET.get("page"))
    return render(
        request,
        "participations/participation_list.html",
        {
            "participations": page_obj,
            "page_obj": page_obj,
            "purchases": Purchase.objects.order_by("product", "id"),
            "users": User.objects.order_by("name", "id"),
            "selected_purchase": purchase_id,
            "selected_user": user_id,
            "status": status,
            "sort": sort,
            "error": error,
        },
    )


def participation_detail(
    request: HttpRequest,
    participation_id: int,
) -> HttpResponse:
    """Показать участие вместе со связанной покупкой и пользователем."""
    participation = get_object_or_404(
        Participation.objects.select_related("purchase", "user"),
        pk=participation_id,
    )
    return render(
        request,
        "participations/participation_detail.html",
        {"participation": participation},
    )


def statistics(request: HttpRequest) -> HttpResponse:
    """Показать число активных участников для каждой покупки."""
    stats = Purchase.objects.annotate(
        participants_count=Count(
            "participations",
            filter=Q(participations__is_cancelled=False),
        ),
    ).order_by("-participants_count", "product", "id")
    return render(
        request,
        "participations/statistics.html",
        {"statistics": stats},
    )
