"""T-017 学习者登录 API-F002-01 / API-F002-03。使用临时 SQLite，禁止清空运行时业务库。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.api.deps import UNAUTHORIZED_MESSAGE
from src.core.config import get_settings
from src.core.security import decode_jwt
from src.db.models import Base
from src.db.session import get_db
from src.main import app
from src.services.learner import LOGIN_INVALID_MESSAGE

_REGISTER_PATH = "/api/learners"
_LOGIN_PATH = "/api/learners/login"
_ME_PATH = "/api/learners/me"


def _override_get_db(db_path: Path) -> Any:
    async_url = f"sqlite+aiosqlite:///{db_path.as_posix()}"
    engine = create_async_engine(async_url, future=True)
    session_maker = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False, autoflush=False
    )

    async def _get_db() -> Any:
        async with session_maker() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise

    _get_db.test_engine = engine  # type: ignore[attr-defined]
    return _get_db


@pytest.fixture
def login_client(tmp_path: Path) -> Iterator[tuple[TestClient, Path]]:
    db_path = tmp_path / "t017-login.db"
    sync_engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    Base.metadata.create_all(sync_engine)
    sync_engine.dispose()

    override = _override_get_db(db_path)
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:
            yield client, db_path
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine = getattr(override, "test_engine", None)
        if engine is not None:
            engine.sync_engine.dispose()


def _assert_error(payload: object, *, code: str, message: str) -> None:
    assert payload == {"code": code, "message": message, "data": None}


def _register(client: TestClient, username: str = "wangli", password: str = "secret1") -> dict[str, Any]:
    response = client.post(_REGISTER_PATH, json={"username": username, "password": password})
    assert response.status_code == 200
    data = response.json()["data"]
    assert isinstance(data, dict)
    return data


def test_login_success_issues_jwt_and_public_learner(
    login_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = login_client
    registered = _register(client)
    response = client.post(
        _LOGIN_PATH,
        json={"username": "wangli", "password": "secret1"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200
    assert body["message"] == "ok"
    data = body["data"]
    assert data["token_type"] == "bearer"
    settings = get_settings()
    assert data["expires_in"] == settings.jwt_expire_seconds
    assert isinstance(data["access_token"], str)
    assert data["access_token"].count(".") == 2
    payload = decode_jwt(
        data["access_token"],
        settings.secret_key,
        settings.jwt_algorithm,
    )
    assert payload["sub"] == str(registered["id"])
    learner = data["learner"]
    assert learner["id"] == registered["id"]
    assert learner["username"] == "wangli"
    assert learner["display_name"] is None
    assert isinstance(learner["created_at"], str)
    assert "password" not in data
    assert "password" not in learner
    assert "password_hash" not in learner


def test_login_wrong_password_returns_unauthorized(
    login_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = login_client
    _register(client)
    response = client.post(
        _LOGIN_PATH,
        json={"username": "wangli", "password": "wrong-pass"},
    )
    assert response.status_code == 401
    _assert_error(response.json(), code="UNAUTHORIZED", message=LOGIN_INVALID_MESSAGE)


def test_login_unknown_username_returns_unauthorized(
    login_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = login_client
    response = client.post(
        _LOGIN_PATH,
        json={"username": "nobody", "password": "secret1"},
    )
    assert response.status_code == 401
    _assert_error(response.json(), code="UNAUTHORIZED", message=LOGIN_INVALID_MESSAGE)


def test_login_missing_password_returns_unauthorized(
    login_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = login_client
    response = client.post(_LOGIN_PATH, json={"username": "wangli"})
    assert response.status_code == 401
    _assert_error(response.json(), code="UNAUTHORIZED", message=LOGIN_INVALID_MESSAGE)


def test_me_with_valid_token_returns_current_learner(
    login_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = login_client
    registered = _register(client)
    login = client.post(
        _LOGIN_PATH,
        json={"username": "wangli", "password": "secret1"},
    )
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    response = client.get(_ME_PATH, headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200
    assert body["message"] == "ok"
    data = body["data"]
    assert data["id"] == registered["id"]
    assert data["username"] == "wangli"
    assert data["display_name"] is None
    assert "password" not in data
    assert "password_hash" not in data


def test_me_without_token_returns_unauthorized(
    login_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = login_client
    response = client.get(_ME_PATH)
    assert response.status_code == 401
    _assert_error(response.json(), code="UNAUTHORIZED", message=UNAUTHORIZED_MESSAGE)


def test_me_with_invalid_token_returns_unauthorized(
    login_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = login_client
    response = client.get(
        _ME_PATH,
        headers={"Authorization": "Bearer not-a-valid-token"},
    )
    assert response.status_code == 401
    _assert_error(response.json(), code="UNAUTHORIZED", message=UNAUTHORIZED_MESSAGE)
