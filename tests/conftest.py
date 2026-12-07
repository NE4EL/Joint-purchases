"""Общие pytest-фикстуры Django: данные изолированы тестовой базой."""

import pytest
from django.contrib.auth import get_user_model

from homepage.models import User as Profile
from participations.models import Participation
from purchases.models import Purchase


@pytest.fixture
def owner(db):
    """Создать владельца и связанный профиль участника."""
    user = get_user_model().objects.create_user(
        username="fixture-owner",
        name="Анна",
        email="owner@example.com",
        password="Fixture-flow_2026!",
    )
    Profile.objects.create(account=user, name=user.name, email=user.email)
    return user


@pytest.fixture
def stranger(db):
    """Создать второго пользователя для проверки границ доступа."""
    user = get_user_model().objects.create_user(
        username="fixture-stranger",
        name="Борис",
        email="other@example.com",
    )
    Profile.objects.create(account=user, name=user.name, email=user.email)
    return user


@pytest.fixture
def purchase(db):
    """Подготовить покупку с местами для проверок фильтров и страниц."""
    return Purchase.objects.create(
        product="Набор кофе",
        price="1200.01",
        min_participants=2,
        max_participants=20,
    )


@pytest.fixture
def participation(owner, purchase):
    """Создать запись с явно заданным владельцем."""
    return Participation.objects.create(
        purchase=purchase,
        user=owner.participant_profile,
        created_by=owner,
    )
