"""Страницы закупок: только Django ORM, без прямых SQL-запросов."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.paginator import Paginator
from django.db import DatabaseError, transaction
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BudgetForm, PurchaseForm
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
    members = purchase.participations.none()
    if request.user.is_authenticated:
        from participations.access import visible_participations
        members = visible_participations(
            purchase.participations.active(), request.user,
        ).select_related("user")
    return render(request, "purchases/purchase_detail.html", {
        "purchase": purchase, "members": members,
    })


def search(request):
    """Подбор по бюджету: GET-данные проверяет Django Form."""
    form = BudgetForm(request.GET if request.GET else None)
    items = Purchase.objects.none()
    if form.is_bound and form.is_valid():
        limit = form.cleaned_data["max_price"]
        if limit is not None:
            items = Purchase.objects.filter(price__lte=limit).order_by(
                "price", "product", "pk",
            )
    return render(request, "purchases/purchase_search.html", {
        "purchases": items, "filter_form": form,
        "max_price": request.GET.get("max_price", ""),
        "error": form.errors.as_text() if form.is_bound else None,
    })


@login_required
@permission_required("purchases.add_purchase", raise_exception=True)
def add_purchase(request):
    """Создать покупку с необязательным изображением."""
    return _purchase_form(request)


@login_required
@permission_required("purchases.change_purchase", raise_exception=True)
def edit_purchase(request, purchase_id):
    """Отредактировать существующий экземпляр через ModelForm.instance."""
    purchase = get_object_or_404(Purchase, pk=purchase_id)
    return _purchase_form(request, purchase)


def _purchase_form(request, purchase=None):
    """Сохранить только валидный POST и выполнить redirect после записи."""
    form = PurchaseForm(
        request.POST if request.method == "POST" else None,
        request.FILES if request.method == "POST" else None,
        instance=purchase,
    )
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                obj = form.save()
            messages.success(request, "Покупка сохранена.")
            return redirect(obj.get_absolute_url())
        except DatabaseError:
            form.add_error(None, "Не удалось сохранить покупку. "
                           "Повторите попытку позже.")
    return render(request, "purchases/purchase_add.html", {
        "form": form, "purchase": purchase,
    })
