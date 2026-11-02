"""Перенос данных из SQLite ПР7 в базу, управляемую Django ORM."""

import sqlite3
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from participations.models import Participation
from purchases.models import Purchase
from users.models import User


class Command(BaseCommand):
    """Импортирует покупки, пользователей и участия с исходными ID."""

    help = "Перенести данные из data/joint_purchases.sqlite через Django ORM"

    def add_arguments(self, parser):
        parser.add_argument(
            "--source",
            default=str(
                Path(__file__).resolve().parents[3]
                / "data"
                / "joint_purchases.sqlite"
            ),
            help="Путь к SQLite-файлу, созданному в ПР7",
        )

    def handle(self, *args, **options):
        source_path = Path(options["source"])
        if not source_path.is_file():
            raise CommandError(f"Исходная база не найдена: {source_path}")

        if Purchase.objects.exists() or User.objects.exists() or (
            Participation.objects.exists()
        ):
            raise CommandError(
                "Целевая база уже содержит данные. Импорт остановлен, "
                "чтобы не перезаписывать записи. Используйте пустую базу."
            )

        connection = sqlite3.connect(f"file:{source_path}?mode=ro", uri=True)
        connection.row_factory = sqlite3.Row
        try:
            purchases = connection.execute(
                "SELECT id, product, price, min_participants, "
                "max_participants FROM purchases ORDER BY id"
            ).fetchall()
            users = connection.execute(
                "SELECT id, name, email FROM users ORDER BY id"
            ).fetchall()
            participations = connection.execute(
                "SELECT id, purchase_id, user_id, is_cancelled "
                "FROM participations ORDER BY id"
            ).fetchall()
        except sqlite3.Error as exc:
            raise CommandError(f"Не удалось прочитать исходную базу: {exc}")
        finally:
            connection.close()

        try:
            with transaction.atomic():
                Purchase.objects.bulk_create(
                    [
                        Purchase(
                            id=row["id"],
                            product=row["product"],
                            price=row["price"],
                            min_participants=row["min_participants"],
                            max_participants=row["max_participants"],
                        )
                        for row in purchases
                    ]
                )
                User.objects.bulk_create(
                    [
                        User(
                            id=row["id"],
                            name=row["name"],
                            email=row["email"],
                        )
                        for row in users
                    ]
                )
                Participation.objects.bulk_create(
                    [
                        Participation(
                            id=row["id"],
                            purchase_id=row["purchase_id"],
                            user_id=row["user_id"],
                            is_cancelled=bool(row["is_cancelled"]),
                        )
                        for row in participations
                    ]
                )
        except Exception as exc:
            raise CommandError(f"Перенос отменён: {exc}") from exc

        self.stdout.write(
            self.style.SUCCESS(
                "Перенос завершён: "
                f"покупок — {len(purchases)}, пользователей — {len(users)}, "
                f"участий — {len(participations)}. ID и связи сохранены."
            )
        )
