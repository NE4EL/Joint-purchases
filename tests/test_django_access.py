"""ПР15: доступ к данным, роли, бизнес-правила и классовые представления."""

import io
from decimal import Decimal

import pytest
from django.contrib.auth.models import Group
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.urls import resolve, reverse
from django.views.generic import (
    CreateView,
    DetailView,
    ListView,
    UpdateView,
)

from participations.forms import ParticipationForm
from participations.models import Participation
from purchases.models import Purchase

pytestmark = pytest.mark.django_db


@pytest.mark.parametrize(
    "name,base",
    [
        ("list", ListView),
        ("detail", DetailView),
        ("add", CreateView),
        ("edit", UpdateView),
    ],
)
def test_cbv_routes(name, base, participation):
    """Существующие именованные адреса обслуживаются generic CBV."""
    kwargs = (
        {"participation_id": participation.pk}
        if name
        in {
            "detail",
            "edit",
        }
        else {}
    )
    route = resolve(reverse(f"participations:{name}", kwargs=kwargs))
    assert issubclass(route.func.view_class, base)


@pytest.mark.parametrize(
    "path,method",
    [
        ("/participations/", "get"),
        ("/participations/add/", "get"),
        ("/participations/statistics/", "get"),
        ("/accounts/profile/", "get"),
    ],
)
def test_anonymous_redirects_to_login(client, path, method):
    """Анонимный пользователь направляется на вход с возвратным адресом."""
    response = getattr(client, method)(path)
    assert response.status_code == 302
    assert response.url.startswith("/accounts/login/?next=")


@pytest.mark.parametrize(
    "action,method",
    [
        ("detail", "get"),
        ("edit", "get"),
        ("edit", "post"),
        ("cancel", "post"),
    ],
)
def test_foreign_object_is_not_accessible(
    client,
    stranger,
    participation,
    action,
    method,
):
    """Подмена ID не раскрывает и не изменяет чужую запись."""
    client.force_login(stranger)
    url = reverse(f"participations:{action}", args=[participation.pk])
    response = getattr(client, method)(
        url, {"purchase": participation.purchase_id},
    )
    assert response.status_code == 404
    participation.refresh_from_db()
    assert participation.status == Participation.Status.ACTIVE
    assert participation.created_by_id != stranger.pk
    assert Participation.objects.count() == 1


def test_owner_list_scope_before_filter_and_pagination(
    client,
    owner,
    stranger,
    participation,
    purchase,
):
    """Фильтры и страницы не расширяют исходную выборку владельца."""
    Participation.objects.bulk_create(
        [
            Participation(
                purchase=purchase,
                user=owner.participant_profile,
                created_by=owner,
            )
            for _ in range(11)
        ],
    )
    alien = Participation.objects.create(
        purchase=purchase,
        user=stranger.participant_profile,
        created_by=stranger,
    )
    client.force_login(owner)
    response = client.get(
        "/participations/",
        {
            "status": "active",
            "sort": "-id",
            "page": "2",
        },
    )
    assert response.status_code == 200
    assert response.context["paginator"].count == 12
    assert len(response.context["participations"]) == 2
    assert "status=active" in response.content.decode()
    assert "sort=-id" in response.content.decode()
    assert alien not in response.context["participations"]
    assert response.context["title"] == "Участия — Совместные покупки"
    response = client.get(
        "/participations/",
        {
            "user": stranger.participant_profile.pk,
        },
    )
    assert response.context["filter_form"].errors
    assert response.context["paginator"].count == 0


def test_owner_assigned_by_server(client, owner, stranger, purchase):
    """Нельзя создать участие от чужого имени или отменить его через POST."""
    client.force_login(owner)
    response = client.post(
        "/participations/add/",
        {
            "purchase": purchase.pk,
            "user": stranger.participant_profile.pk,
            "created_by": stranger.pk,
            "status": "cancelled",
        },
    )
    assert response.status_code == 302
    item = Participation.objects.get()
    assert item.created_by == owner
    assert item.user == owner.participant_profile
    assert item.status == Participation.Status.ACTIVE


def test_owner_edit_and_cancel(client, owner, participation):
    """Владелец сохраняет свою запись и отменяет её без удаления истории."""
    client.force_login(owner)
    url = reverse("participations:edit", args=[participation.pk])
    response = client.post(url, {"purchase": participation.purchase_id})
    assert response.status_code == 302
    response = client.post(
        reverse("participations:cancel", args=[participation.pk]),
    )
    assert response.status_code == 302
    participation.refresh_from_db()
    assert participation.status == Participation.Status.CANCELLED
    assert Participation.objects.count() == 1


@pytest.mark.parametrize(
    "status,active_count",
    [
        ("active", 1),
        ("cancelled", 0),
        ("completed", 0),
    ],
)
def test_queryset_status_counts(participation, status, active_count):
    """При подсчёте мест только active занимает место."""
    participation.status = status
    participation.save()
    item = Purchase.objects.with_participants().get(
        pk=participation.purchase_id,
    )
    assert item.participants_count == active_count
    assert item.free_slots == item.max_participants - active_count
    assert item.price == Decimal("1200.01")


def test_capacity_validation_and_edit_self(participation, stranger):
    """Новая запись конфликтует с полной покупкой, сама с собой - нет."""
    purchase = participation.purchase
    purchase.max_participants = 1
    purchase.min_participants = 1
    purchase.save()
    participation.full_clean()
    extra = Participation(
        purchase=purchase,
        user=stranger.participant_profile,
        created_by=stranger,
    )
    with pytest.raises(ValidationError, match="В покупке нет мест"):
        extra.full_clean()
    participation.status = Participation.Status.CANCELLED
    participation.save()
    extra.full_clean()


def test_role_permissions_and_purchase_mutation(
    client, owner, participation,
):
    """Роль менеджера выдаёт явные права, обычному участнику их не дают."""
    call_command("setup_roles", stdout=io.StringIO())
    call_command("setup_roles", stdout=io.StringIO())
    manager = Group.objects.get(name="Менеджеры закупок")
    assert manager.permissions.count() == 7
    client.force_login(owner)
    assert client.get("/purchases/add/").status_code == 403
    owner.groups.add(manager)
    owner = type(owner).objects.get(pk=owner.pk)
    assert owner.has_perm("purchases.add_purchase")
    client.force_login(owner)
    assert client.get("/purchases/add/").status_code == 200


def test_manager_can_explicitly_manage_other_records(
    client,
    stranger,
    participation,
):
    """Исключение для менеджера работает лишь после назначения роли."""
    call_command("setup_roles", stdout=io.StringIO())
    stranger.groups.add(Group.objects.get(name="Менеджеры закупок"))
    client.force_login(stranger)
    response = client.get(
        reverse("participations:detail", args=[participation.pk]),
    )
    assert response.status_code == 200
    response = client.post(
        reverse("participations:cancel", args=[participation.pk]),
    )
    assert response.status_code == 302


def test_missing_object_and_invalid_form(client, owner, purchase):
    """Неизвестный объект даёт 404, ошибка формы сохраняет введённые данные."""
    client.force_login(owner)
    assert client.get("/participations/999999/").status_code == 404
    response = client.post("/participations/add/", {"purchase": "bad"})
    assert response.status_code == 200
    assert response.context["form"]["purchase"].value() == "bad"
    assert response.context["form"].errors
    assert not Participation.objects.exists()
    assert ParticipationForm({"purchase": purchase.pk}).is_bound


def test_private_status_statistics(client, owner, stranger, participation):
    """Группировка по статусам не включает чужие участия."""
    Participation.objects.create(
        purchase=participation.purchase,
        user=stranger.participant_profile,
        created_by=stranger,
        status="cancelled",
    )
    client.force_login(owner)
    response = client.get("/participations/statistics/")
    assert list(response.context["statuses"]) == [
        {"status": "active", "total": 1},
    ]


def test_public_detail_does_not_expose_members(client, participation):
    """Публичный каталог не раскрывает имена чужих участников."""
    response = client.get(participation.purchase.get_absolute_url())
    assert response.status_code == 200
    assert list(response.context["members"]) == []
