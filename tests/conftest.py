import os

import pytest
from flask_migrate import downgrade, upgrade
from sqlalchemy import create_engine, text

from app import create_app
from app.config import database_url, make_config
from app.models import db

# Окрема БД, щоб тести не чіпали дані локальної розробки
TEST_DATABASE = os.environ.get("POSTGRES_DB", "expense") + "_test"


def ensure_test_database():
    engine = create_engine(database_url("postgres"), isolation_level="AUTOCOMMIT")
    with engine.connect() as connection:
        exists = connection.scalar(
            text("SELECT 1 FROM pg_database WHERE datname = :name"),
            {"name": TEST_DATABASE},
        )
        if not exists:
            connection.execute(text(f'CREATE DATABASE "{TEST_DATABASE}"'))
    engine.dispose()


@pytest.fixture(scope="session")
def app():
    """Застосунок із тестовою БД, схему якої створюють міграції.

    Міграції проганяються вниз до нуля і знову вгору, тож downgrade теж
    перевіряється при кожному запуску тестів.
    """
    ensure_test_database()
    app = create_app(make_config(TEST_DATABASE))
    with app.app_context():
        upgrade()
        downgrade(revision="base")
        upgrade()
    yield app
    with app.app_context():
        db.engine.dispose()


@pytest.fixture
def client(app):
    """Клієнт до застосунку з порожньою БД; лічильники id починаються з 1."""
    with app.app_context():
        db.session.execute(
            text(
                "TRUNCATE users, categories, accounts, records RESTART IDENTITY CASCADE"
            )
        )
        db.session.commit()
    return app.test_client()
