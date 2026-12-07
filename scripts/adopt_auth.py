"""Без сброса БД принять совместимую auth_user как accounts.User.

Выполнить один раз ПЕРЕД migrate при обновлении существующей SQLite-базы.
Для новой базы операция не нужна. Физическая схема accounts.0001_initial
совместима со стандартной auth_user; новые поля добавляют следующие миграции.
"""

import argparse
import os
import sqlite3
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent


def main():
    """Проверить схему и сохранить резервную копию перед переносом."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--database",
        type=Path,
        default=Path(
            os.environ.get("DJANGO_DB_PATH", ROOT / "db.sqlite3"),
        ),
    )
    path = parser.parse_args().database.resolve()
    if not path.exists():
        sys.stdout.write("Новая база: запускайте manage.py migrate.\n")
        return
    conn = sqlite3.connect(path)
    try:
        tables = {
            r[0]
            for r in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'",
            )
        }
        if "auth_user" not in tables or "django_migrations" not in tables:
            raise SystemExit("Это не существующая Django SQLite-база.")
        if conn.execute(
            "SELECT 1 FROM django_migrations WHERE app='accounts' "
            "AND name='0001_initial'",
        ).fetchone():
            sys.stdout.write("Учётные записи уже перенесены.\n")
            return
        expected = {
            "id",
            "password",
            "last_login",
            "is_superuser",
            "username",
            "first_name",
            "last_name",
            "email",
            "is_staff",
            "is_active",
            "date_joined",
        }
        actual = {r[1] for r in conn.execute("PRAGMA table_info(auth_user)")}
        if actual != expected or not {
            "auth_user_groups",
            "auth_user_user_permissions",
        }.issubset(tables):
            raise SystemExit("Схема auth_user отличается; перенос остановлен.")
        if not conn.execute(
            "SELECT 1 FROM django_migrations WHERE app='auth' "
            "AND name='0012_alter_user_first_name_max_length'",
        ).fetchone():
            raise SystemExit("Сначала примените исходные миграции auth.")
        backup_dir = ROOT / "backups"
        backup_dir.mkdir(exist_ok=True)
        backup = backup_dir / (
            "before-pr14-"
            + datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            + ".sqlite3"
        )
        with sqlite3.connect(backup) as target:
            conn.backup(target)
        with conn:
            conn.execute(
                "INSERT INTO django_migrations(app,name,applied) "
                "VALUES('accounts','0001_initial',CURRENT_TIMESTAMP)",
            )
        sys.stdout.write(f"Учётные записи сохранены. Копия: {backup}\n")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
