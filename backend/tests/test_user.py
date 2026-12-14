from importlib import import_module
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine


@pytest.fixture
def client(monkeypatch, tmp_path):
    # Эти настройки нужны при импорте приложения.
    monkeypatch.setenv("DB_ADDR", "localhost")
    monkeypatch.setenv("DB_USER", "test")
    monkeypatch.setenv("DB_PASSWORD", "test")
    monkeypatch.setenv("DB_NAME", "test")

    from user_backend.__main__ import app
    from user_backend.db import Database
    from user_backend.models.base import Base
    from user_backend.models.user import User
    user_router = import_module("user_backend.routers.user")

    # Создаём таблицы и добавляем пользователя, которого запросит тест.
    db_url = f"sqlite:///{tmp_path / 'users.sqlite3'}"
    engine = create_engine(db_url)
    try:
        Base.metadata.create_all(engine)
        with Database(db_url) as db:
            db.add(User(id=1, name="Ivan Ivanov", age=25, male=True))

        # Направляем запросы обработчика во временную базу.
        monkeypatch.setattr(user_router, "Database", lambda: Database(db_url))
        with TestClient(app) as test_client:
            yield test_client
    finally:
        engine.dispose()

def test_get_existed_user(client):
    """Получение существующего пользователя по ID."""
    response = client.get("/api/v1/users/1")

    assert response.status_code == 200
    assert response.json() == {
        "id": 1,
        "name": "Ivan Ivanov",
        "age": 25,
        "male": True,
    }
