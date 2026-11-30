"""Выборки, связи, статистика и пагинация средствами Django ORM."""

from django.contrib import messages
from django.core.paginator import Paginator
from django.db import DatabaseError, transaction
from django.db.models import Avg, Count, F, Max, Min, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from homepage.models import User
from purchases.models import Purchase
from .forms import ORDERING, ParticipationFilterForm, ParticipationForm
from .models import Participation


def participations(request):
    """Фильтрация, поиск по связанным полям и безопасная сортировка."""
    items = Participation.objects.with_related()
    form = ParticipationFilterForm(request.GET if request.GET else None)
    ordering = ORDERING["id"]
    if form.is_bound:
        if form.is_valid():
            data = form.cleaned_data
            if data["status"]:
                items = items.filter(status=data["status"])
            if data["purchase"]:
                items = items.filter(purchase=data["purchase"])
            if data["user"]:
                items = items.filter(user=data["user"])
            if data["q"]:
                items = items.filter(
                    Q(purchase__product__icontains=data["q"])
                    | Q(user__name__icontains=data["q"])
                    | Q(user__email__icontains=data["q"]),
                )
            ordering = ORDERING[data["sort"] or "id"]
        else:
            items = items.none()
    page = Paginator(items.order_by(*ordering), 10).get_page(
        request.GET.get("page"),
    )
    return render(request, "participations/participation_list.html", {
        "participations": page, "page_obj": page, "filter_form": form,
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


def add_participation(request):
    """Создать активное участие с проверкой доступного места."""
    return _participation_form(request)


def edit_participation(request, participation_id):
    """Сохранить статус и не считать запись конфликтующей с собой."""
    item = get_object_or_404(Participation, pk=participation_id)
    return _participation_form(request, item)


def _participation_form(request, item=None):
    """Валидировать ModelForm и сохранять внутри одной транзакции."""
    form = ParticipationForm(
        request.POST if request.method == "POST" else None, instance=item,
    )
    if request.method == "POST":
        try:
            with transaction.atomic():
                # Блокировка покупок поддерживающими её СУБД.
                # SQLite сериализует записи; отказ записи обрабатывается ниже.
                raw = request.POST.get("purchase", "")
                ids = [item.purchase_id] if item else []
                if raw.isdecimal() and len(raw) < 19:
                    ids.append(int(raw))
                list(Purchase.objects.select_for_update().filter(
                    pk__in=ids,
                ).order_by("pk"))
                if form.is_valid():
                    obj = form.save(commit=False)
                    if item:
                        obj.save(update_fields=["purchase", "user"])
                    else:
                        obj.save()
                    messages.success(request, "Участие сохранено.")
                    return redirect("participations:detail", obj.pk)
        except DatabaseError:
            form.add_error(None, "Не удалось сохранить участие. "
                           "Повторите попытку позже.")
    return render(request, "participations/participation_form.html", {
        "form": form, "participation": item,
    })


@require_POST
def cancel_participation(request, participation_id):
    """Отменять только активное участие и только через защищённый POST."""
    item = get_object_or_404(Participation, pk=participation_id)
    Participation.objects.filter(pk=item.pk).active().update(
        status=Participation.Status.CANCELLED,
    )
    messages.success(request, "Отмена обработана. История участия сохранена.")
    return redirect("participations:detail", item.pk)
