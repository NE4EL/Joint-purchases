"""Выборки, связи, статистика и пагинация средствами Django ORM."""

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import DatabaseError, transaction
from django.db.models import Avg, Count, F, Max, Min, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.views.generic import CreateView, DetailView, ListView, UpdateView
from django.views.decorators.http import require_POST

from homepage.mixins import DataMixin
from homepage.models import User
from purchases.models import Purchase
from .access import ParticipationAccessMixin, visible_participations
from .forms import ORDERING, ParticipationFilterForm, ParticipationForm
from .models import Participation


class ParticipationListView(ParticipationAccessMixin, DataMixin, ListView):
    """Список с формой GET-фильтрации и встроенной пагинацией ListView."""

    model = Participation
    template_name = "participations/participation_list.html"
    context_object_name = "participations"
    title = "Участия — Совместные покупки"

    def get_queryset(self):
        """Применить только проверенные фильтры к исходной выборке."""
        items = super().get_queryset().with_related()
        self.filter_form = ParticipationFilterForm(
            self.request.GET if self.request.GET else None,
            actor=self.request.user,
        )
        ordering = ORDERING["id"]
        if self.filter_form.is_bound:
            if not self.filter_form.is_valid():
                return items.none()
            data = self.filter_form.cleaned_data
            for field in ("status", "purchase", "user"):
                if data[field]:
                    items = items.filter(**{field: data[field]})
            if data["q"]:
                items = items.filter(
                    Q(purchase__product__icontains=data["q"])
                    | Q(user__name__icontains=data["q"])
                    | Q(user__email__icontains=data["q"]),
                )
            ordering = ORDERING[data["sort"] or "id"]
        return items.order_by(*ordering)

    def get_context_data(self, **kwargs):
        """Добавить форму, не теряя page_obj и paginator ListView."""
        context = super().get_context_data(**kwargs)
        context["filter_form"] = self.filter_form
        return context


class ParticipationDetailView(ParticipationAccessMixin, DataMixin, DetailView):
    """Карточка участия, JOIN связанных объектов и стандартный 404."""

    queryset = Participation.objects.with_related()
    pk_url_kwarg = "participation_id"
    context_object_name = "participation"
    template_name = "participations/participation_detail.html"
    title = "Карточка участия"


@login_required
def statistics(request):
    """Нулевые покупки, статусы, цены, набор минимума и активность людей."""
    purchases = Purchase.objects.with_participants()
    personal = visible_participations(
        Participation.objects.all(), request.user,
    )
    return render(
        request,
        "participations/statistics.html",
        {
            "statistics": purchases.order_by("-participants_count", "pk"),
            "prices": Purchase.objects.aggregate(
                minimum=Min("price"),
                average=Avg("price"),
                maximum=Max("price"),
            ),
            "statuses": personal.values("status")
            .annotate(
                total=Count("pk"),
            )
            .order_by("status"),
            "reached": purchases.filter(
                participants_count__gte=F("min_participants"),
            ).count(),
            "empty": purchases.filter(participants_count=0).count(),
            "available": Purchase.objects.available().count(),
            "active_users": User.objects.filter(
                participations__status="active",
            )
            .distinct()
            .count(),
        },
    )


class ParticipationFormMixin(DataMixin):
    """Общая форма и транзакция создания и редактирования."""

    model = Participation
    form_class = ParticipationForm
    template_name = "participations/participation_form.html"
    pk_url_kwarg = "participation_id"
    context_object_name = "participation"

    def get_form_kwargs(self):
        """Назначить профиль и владельца на сервере до валидации модели."""
        kwargs = super().get_form_kwargs()
        if kwargs.get("instance") is None:
            actor = self.request.user
            kwargs["instance"] = Participation(created_by=actor)
        return kwargs

    def post(self, request, *args, **kwargs):
        """Проверять доступность и сохранять в одной транзакции."""
        try:
            with transaction.atomic():
                raw = request.POST.get("purchase", "")
                if raw.isdecimal() and len(raw) < 19:
                    list(
                        Purchase.objects.select_for_update().filter(
                            pk=int(raw),
                        ),
                    )
                return super().post(request, *args, **kwargs)
        except DatabaseError:
            form = self.get_form()
            form.add_error(
                None, "Не удалось сохранить участие. Повторите попытку позже.",
            )
            return self.form_invalid(form)

    def form_valid(self, form):
        """Не менять статус при редактировании, выполнить PRG."""
        obj = form.save(commit=False)
        if obj.pk:
            obj.save(update_fields=["purchase", "user"])
        else:
            actor = self.request.user
            obj.created_by = actor
            obj.user, _ = User.objects.get_or_create(
                account=actor,
                defaults={
                    "name": actor.name or actor.username,
                    "email": actor.email,
                },
            )
            obj.save()
        self.object = obj
        messages.success(self.request, "Участие сохранено.")
        return redirect("participations:detail", obj.pk)


class ParticipationCreateView(
    ParticipationAccessMixin,
    ParticipationFormMixin,
    CreateView,
):
    """Создание участия через существующую ModelForm."""

    title = "Новое участие"


class ParticipationUpdateView(
    ParticipationAccessMixin,
    ParticipationFormMixin,
    UpdateView,
):
    """Редактирование существующего экземпляра модели."""

    title = "Редактирование участия"


@login_required
@require_POST
def cancel_participation(request, participation_id):
    """Отменять только активное участие и только через защищённый POST."""
    item = get_object_or_404(
        visible_participations(
            Participation.objects.all(),
            request.user,
            write=True,
        ),
        pk=participation_id,
    )
    Participation.objects.filter(pk=item.pk).active().update(
        status=Participation.Status.CANCELLED,
    )
    messages.success(request, "Отмена обработана. История участия сохранена.")
    return redirect("participations:detail", item.pk)
