"""Воспроизводимое создание групп и назначение разрешений."""

from django.contrib.auth.models import Group, Permission
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """Создать роли без выдачи пользователям прав автоматически."""

    help = "Создать группы Участники и Менеджеры закупок"

    def handle(self, *args, **options):
        """Идемпотентно назначить permissions; учётные записи не менять."""
        roles = {
            "Участники": {
                "participations": [
                    "view_participation",
                    "add_participation",
                    "change_participation",
                ],
            },
            "Менеджеры закупок": {
                "participations": [
                    "view_participation",
                    "add_participation",
                    "change_participation",
                    "view_all_participations",
                ],
                "purchases": [
                    "view_purchase",
                    "add_purchase",
                    "change_purchase",
                ],
            },
        }
        for name, apps in roles.items():
            group, _ = Group.objects.get_or_create(name=name)
            ids = []
            for app, codenames in apps.items():
                ids += list(
                    Permission.objects.filter(
                        content_type__app_label=app,
                        codename__in=codenames,
                    ).values_list("pk", flat=True),
                )
            group.permissions.set(ids)
            self.stdout.write(f"{name}: {len(ids)} разрешений")
