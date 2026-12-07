"""Однократная подготовка SQLite из ПР11 перед migrate. Сервер должен быть остановлен."""

import argparse
from datetime import datetime
from pathlib import Path
import sqlite3


def prepare_database(path):
    path = Path(path).resolve()
    if not path.exists():
        return "Новая база: подготовка не требуется."
    with sqlite3.connect(path) as connection:
        tables = {row[0] for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table'",
        )}
        if "auth_user" not in tables or "django_migrations" not in tables:
            return "Старая пользовательская таблица отсутствует: выполните migrate."
        if connection.execute(
            "SELECT 1 FROM django_migrations WHERE app='users' AND name='0001_initial'",
        ).fetchone():
            return "Переход уже подготовлен."
        expected = {"id", "password", "last_login", "is_superuser", "username", "first_name",
                    "last_name", "email", "is_staff", "is_active", "date_joined"}
        columns = {row[1] for row in connection.execute("PRAGMA table_info(auth_user)")}
        if columns != expected or not {"auth_user_groups", "auth_user_user_permissions"} <= tables:
            raise RuntimeError("Схема auth_user отличается от ПР11. База не изменена.")
        if connection.execute("PRAGMA foreign_key_check").fetchall():
            raise RuntimeError("В базе есть нарушенные связи. База не изменена.")
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup = path.with_name(f"{path.stem}.before_users_{stamp}.sqlite3")
        with sqlite3.connect(backup) as copy:
            connection.backup(copy)
        # users.User сохраняет все старые столбцы и имена M2M-таблиц.
        # Создавать auth_user повторно нельзя; фиксируем только соответствие состояния.
        connection.execute(
            "INSERT INTO django_migrations(app,name,applied) VALUES('users','0001_initial',?)",
            (datetime.now().isoformat(),),
        )
        return (f"Резервная копия: {backup}\n"
                "Подготовлено. Теперь выполните python manage.py migrate.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", default=Path(__file__).resolve().parents[1] / "db.sqlite3")
    print(prepare_database(parser.parse_args().database))
