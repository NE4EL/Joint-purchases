"""Связать прежних участников с аккаунтами без потери истории."""

from django.db import migrations


def link_accounts(apps, schema_editor):
    profile_model = apps.get_model("homepage", "User")
    account_model = apps.get_model("accounts", "User")
    participation = apps.get_model("participations", "Participation")
    for profile in profile_model.objects.filter(account__isnull=True):
        matches = account_model.objects.filter(email__iexact=profile.email)
        account = matches.first() if profile.email and matches.count() == 1 else None
        if account and profile_model.objects.filter(account_id=account.pk).exists():
            account = None
        if account is None:
            username = f"legacy-{profile.pk}"
            while account_model.objects.filter(username=username).exists():
                username += "-old"
            account = account_model.objects.create(
                username=username, name=profile.name, email=profile.email,
                password="!",  # Без придуманного или опубликованного пароля.
            )
        elif not account.name:
            account.name = profile.name
            account.save(update_fields=["name"])
        profile.account_id = account.pk
        profile.save(update_fields=["account"])
        participation.objects.filter(
            user_id=profile.pk, created_by__isnull=True,
        ).update(created_by_id=account.pk)


class Migration(migrations.Migration):
    dependencies = [
        ("homepage", "0002_user_account"),
        ("accounts", "0002_user_name"),
        ("participations", "0008_alter_participation_options"),
    ]
    operations = [migrations.RunPython(link_accounts, migrations.RunPython.noop)]
