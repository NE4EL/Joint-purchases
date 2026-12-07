"""Однократный атомарный перенос SQLite ПР7 в управляемые ORM-таблицы."""

import sqlite3
from decimal import Decimal
from pathlib import Path

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.management.base import BaseCommand, CommandError
from django.db import DatabaseError, transaction

from accounts.services import link_legacy_profile
from homepage.models import User
from participations.models import Participation
from purchases.models import Purchase


class Command(BaseCommand):
    """Перенос данных без перезаписи существующей базы."""

    help = "Перенести данные ПР7 в пустые ORM-таблицы, сохранив ID и связи"

    def add_arguments(self, parser):
        """Добавить путь к исходной SQLite-базе."""
        parser.add_argument(
            "--source", type=Path,
            default=settings.BASE_DIR / "data" / "joint_purchases.sqlite",
        )

    def handle(self, *args, **options):
        """Проверить и перенести записи в одной транзакции."""
        source = options["source"].resolve()
        if not source.is_file():
            raise CommandError(f"Исходная база не найдена: {source}")
        if source == Path(settings.DATABASES["default"]["NAME"]).resolve():
            raise CommandError("Исходная и целевая базы должны различаться.")
        try:
            conn = sqlite3.connect(source.as_uri() + "?mode=ro", uri=True)
            conn.row_factory = sqlite3.Row
            try:
                data = {table: [dict(row) for row in conn.execute(
                    f"SELECT * FROM {table} ORDER BY id",  # fixed table names
                )] for table in ("users", "purchases", "participations")}
            finally:
                conn.close()
            with transaction.atomic():
                if (User.objects.exists() or Purchase.objects.exists()
                        or Participation.objects.exists()):
                    raise CommandError(
                        "Целевые таблицы не пусты. Повторный импорт запрещён, "
                        "чтобы не перезаписать изменения.",
                    )
                for model, table in (
                    (User, "users"), (Purchase, "purchases"),
                    (Participation, "participations"),
                ):
                    for row in data[table]:
                        if model is Purchase:
                            row["price"] = Decimal(str(row["price"]))
                        if model is Participation:
                            row["status"] = (
                                "cancelled" if row.pop("is_cancelled")
                                else "active"
                            )
                        obj = model(**row)
                        obj.full_clean()
                        obj.save(force_insert=True)
                    self.stdout.write(f"{table}: {len(data[table])}")
                for profile in User.objects.all():
                    link_legacy_profile(profile)
        except (
            sqlite3.Error, ValueError, ValidationError, DatabaseError,
        ) as exc:
            raise CommandError(f"Ошибка переноса данных: {exc}") from exc
        self.stdout.write(
            self.style.SUCCESS("Перенос завершён без потери ID."),
        )
