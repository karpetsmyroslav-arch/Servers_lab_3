import os

from sqlalchemy import URL


def database_url(database=None):
    """Адреса БД зі змінних середовища POSTGRES_*.

    Значення за замовчуванням збігаються з docker-compose.yaml, тож для
    локальної розробки достатньо запустити контейнер db.
    """
    return URL.create(
        "postgresql+psycopg",
        username=os.environ.get("POSTGRES_USER", "expense"),
        password=os.environ.get("POSTGRES_PASSWORD", "expense"),
        host=os.environ.get("POSTGRES_HOST", "localhost"),
        port=int(os.environ.get("POSTGRES_PORT", "5432")),
        database=database or os.environ.get("POSTGRES_DB", "expense"),
    )


def make_config(database=None):
    return {
        "SQLALCHEMY_DATABASE_URI": database_url(database),
        "SQLALCHEMY_ENGINE_OPTIONS": {
            # Перевіряти з'єднання перед використанням: БД могла перезапуститися
            "pool_pre_ping": True,
            # Час у відповідях завжди в UTC незалежно від налаштувань сервера
            "connect_args": {"options": "-c timezone=UTC"},
        },
    }
