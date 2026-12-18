from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext

from app import create_app
from app.config import make_config
from app.models import db
from tests.conftest import TEST_DATABASE


def test_migrations_match_models(app):
    """Схема після міграцій збігається з моделями ORM: нової міграції не треба."""
    with app.app_context(), db.engine.connect() as connection:
        diff = compare_metadata(MigrationContext.configure(connection), db.metadata)

    assert diff == []


def test_data_survives_app_restart(app, client):
    """Дані зберігаються в БД, а не в пам'яті процесу."""
    client.post("/user", json={"name": "Anna"})

    restarted = create_app(make_config(TEST_DATABASE)).test_client()

    assert restarted.get("/users").get_json() == [{"id": 1, "name": "Anna"}]
