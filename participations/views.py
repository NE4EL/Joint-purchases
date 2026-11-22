"""Выборки, связи, статистика и пагинация средствами Django ORM."""

from django.core.paginator import Paginator
from django.db.models import Avg, Count, F, Max, Min, Q
from django.shortcuts import get_object_or_404, render

from homepage.models import User
from purchases.models import Purchase
from .models import Participation


def participations(request):
    """Фильтрация, поиск по связанным полям и безопасная сортировка."""
    items = Participation.objects.with_related()
    status = request.GET.get("status", "")
    if status == "active":
        items = items.active()
    elif status == "cancelled":
        items = items.cancelled()
    elif status == "completed":
        items = items.filter(status=Participation.Status.COMPLETED)
    purchase_id = request.GET.get("purchase", "")
    if purchase_id.isdecimal() and len(purchase_id) < 19:
        items = items.filter(purchase_id=int(purchase_id))
    query = request.GET.get("q", "").strip()
    if query:
        items = items.filter(
            Q(purchase__product__icontains=query)
            | Q(user__name__icontains=query)
            | Q(user__email__icontains=query),
        )
    ordering = {"id": ("pk",), "-id": ("-pk",),
                "product": ("purchase__product", "user__name", "pk"),
                "user": ("user__name", "pk")}
    sort = request.GET.get("sort", "id")
    items = items.order_by(*ordering.get(sort, ordering["id"]))
    page = Paginator(items, 10).get_page(request.GET.get("page"))
    return render(request, "participations/participation_list.html", {
        "participations": page, "page_obj": page, "query": query,
        "status": status, "sort": sort,
        "purchase_options": Purchase.objects.values("id", "product"),
    })


def participation_detail(request, participation_id):
    """Отсутствующее участие возвращает HTTP 404."""
    item = get_object_or_404(
        Participation.objects.with_related(), pk=participation_id,
    )
    return render(request, "participations/participation_detail.html", {
        "participation": item,
    })


def statistics(request):
    """Нулевые покупки, статусы, цены, набор минимума и активность людей."""
    purchases = Purchase.objects.with_participants()
    return render(request, "participations/statistics.html", {
        "statistics": purchases.order_by("-participants_count", "pk"),
        "prices": Purchase.objects.aggregate(
            minimum=Min("price"), average=Avg("price"), maximum=Max("price"),
        ),
        "statuses": Participation.objects.values("status").annotate(
            total=Count("pk"),
        ).order_by("status"),
        "reached": purchases.filter(
            participants_count__gte=F("min_participants"),
        ).count(),
        "empty": purchases.filter(participants_count=0).count(),
        "available": Purchase.objects.available().count(),
        "active_users": User.objects.filter(
            participations__status="active",
        ).distinct().count(),
    })
