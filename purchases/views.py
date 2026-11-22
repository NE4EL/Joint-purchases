"""Страницы закупок: только Django ORM, без прямых SQL-запросов."""

from decimal import Decimal, InvalidOperation

from django.core.paginator import Paginator
from django.db import DatabaseError, transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import PurchaseForm
from .models import Purchase


def purchases(request):
    """Каталог, поиск товара и наличие свободных мест."""
    items = Purchase.objects.all().with_participants()
    query = request.GET.get("q", "").strip()
    if query:
        items = items.filter(product__icontains=query)
    if request.GET.get("available") == "1":
        items = items.filter(free_slots__gt=0)
    ordering = {"name": ("product", "pk"), "price": ("price", "pk"),
                "-price": ("-price", "pk")}
    sort = request.GET.get("sort", "name")
    items = items.order_by(*ordering.get(sort, ordering["name"]))
    page = Paginator(items, 10).get_page(request.GET.get("page"))
    return render(request, "purchases/purchase_list.html", {
        "purchases": page, "page_obj": page, "query": query, "sort": sort,
    })


def purchase_detail(request, purchase_id=None, slug=None):
    """Карточка с активными связанными участиями без N+1."""
    purchase = get_object_or_404(
        Purchase.objects.with_participants(),
        **({"slug": slug} if slug is not None else {"pk": purchase_id}),
    )
    members = purchase.participations.active().select_related("user")
    return render(request, "purchases/purchase_detail.html", {
        "purchase": purchase, "members": members,
    })


def search(request):
    """Бюджет проверяется до передачи в запрос, включая NaN и Infinity."""
    raw = request.GET.get("max_price", "")
    items = Purchase.objects.none()
    error = None
    if raw:
        try:
            limit = Decimal(raw)
            if not limit.is_finite() or limit < 0 or limit > 9999999999:
                raise ValueError
            items = Purchase.objects.filter(price__lte=limit).order_by(
                "price", "product", "pk",
            )
        except (InvalidOperation, ValueError):
            error = "Введите конечную неотрицательную цену до 9 999 999 999."
    return render(request, "purchases/purchase_search.html", {
        "purchases": items, "max_price": raw, "error": error,
    })


def add_purchase(request):
    """Существующая форма добавления сохраняет проверенную модель ORM."""
    form = PurchaseForm(request.POST or None)
    error = None
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                form.save()
            return redirect("purchases:list")
        except DatabaseError:
            error = "Не удалось сохранить покупку. Повторите попытку позже."
    elif request.method == "POST":
        error = " ".join(str(e) for errors in form.errors.values()
                         for e in errors)
    return render(request, "purchases/purchase_add.html", {
        "error": error, "form": request.POST,
    })
