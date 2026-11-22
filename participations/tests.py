"""Регрессия переноса булева признака отмены в три состояния."""

from django.db import connection
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase


class StatusMigrationTests(TransactionTestCase):
    """Проверить миграцию на исторических моделях ПР9."""

    def test_cancelled_flag_is_preserved(self):
        """Отменённые и активные записи сохраняют ID и связи."""
        executor = MigrationExecutor(connection)
        target = [("participations", "0001_initial"),
                  ("purchases", "0001_initial")]
        executor.migrate(target)
        try:
            apps = executor.loader.project_state(target).apps
            user = apps.get_model("homepage", "User").objects.create(
                name="История", email="history@example.com",
            )
            purchase = apps.get_model("purchases", "Purchase").objects.create(
                product="Товар", price="100.01", min_participants=1,
                max_participants=5,
            )
            model = apps.get_model("participations", "Participation")
            active = model.objects.create(purchase=purchase, user=user)
            cancelled = model.objects.create(
                purchase=purchase, user=user, is_cancelled=True,
            )
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
            from .models import Participation
            self.assertEqual(Participation.objects.get(pk=active.pk).status,
                             "active")
            record = Participation.objects.get(pk=cancelled.pk)
            self.assertEqual(record.status, "cancelled")
            self.assertEqual(record.purchase_id, purchase.pk)
            self.assertEqual(record.user_id, user.pk)
        finally:
            executor = MigrationExecutor(connection)
            executor.migrate(executor.loader.graph.leaf_nodes())
