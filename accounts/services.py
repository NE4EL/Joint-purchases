"""Связывание импортируемой истории с пользовательской подсистемой."""

from django.contrib.auth import get_user_model
from django.db import transaction


@transaction.atomic
def link_legacy_profile(profile):
    """Административный импорт не выдаёт пользователю открытый пароль."""
    if profile.account_id:
        return profile.account
    model = get_user_model()
    matches = model.objects.filter(email__iexact=profile.email)
    account = (
        matches.first() if profile.email and matches.count() == 1 else None
    )
    if account and hasattr(account, "participant_profile"):
        account = None
    if account is None:
        username = f"legacy-{profile.pk}"
        while model.objects.filter(username=username).exists():
            username += "-old"
        account = model.objects.create_user(
            username=username,
            name=profile.name,
            email=profile.email,
        )
    profile.account = account
    profile.save(update_fields=["account"])
    profile.participations.filter(created_by__isnull=True).update(
        created_by=account,
    )
    return account
