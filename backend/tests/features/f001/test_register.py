"""T-016 学习者注册 API-F001-01。使用临时 SQLite，禁止清空运行时业务库。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import bcrypt
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.db.models import Base
from src.db.session import get_db
from src.main import app
from src.services.learner import REGISTER_CONFLICT_MESSAGE, REGISTER_VALIDATION_MESSAGE

_REGISTER_PATH = "/api/learners"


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
def register_client(tmp_path: Path) -> Iterator[tuple[TestClient, Path]]:
    db_path = tmp_path / "t016-register.db"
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


def test_register_success_returns_public_learner(
    register_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = register_client
    response = client.post(
        _REGISTER_PATH,
        json={"username": "newuser", "password": "secret1"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["code"] == 200
    assert body["message"] == "ok"
    data = body["data"]
    assert data["username"] == "newuser"
    assert data["display_name"] is None
    assert isinstance(data["id"], int)
    assert data["id"] >= 1
    assert isinstance(data["created_at"], str)
    assert "password" not in data
    assert "password_hash" not in data


def test_register_duplicate_username_returns_conflict(
    register_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = register_client
    first = client.post(
        _REGISTER_PATH,
        json={"username": "dupuser", "password": "secret1"},
    )
    assert first.status_code == 200
    second = client.post(
        _REGISTER_PATH,
        json={"username": "dupuser", "password": "secret1"},
    )
    assert second.status_code == 409
    _assert_error(second.json(), code="CONFLICT", message=REGISTER_CONFLICT_MESSAGE)


def test_register_missing_password_returns_validation_error(
    register_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = register_client
    response = client.post(_REGISTER_PATH, json={"username": "onlyuser"})
    assert response.status_code == 400
    _assert_error(
        response.json(),
        code="VALIDATION_ERROR",
        message=REGISTER_VALIDATION_MESSAGE,
    )


def test_register_short_password_returns_validation_error(
    register_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = register_client
    response = client.post(
        _REGISTER_PATH,
        json={"username": "shortpw", "password": "123"},
    )
    assert response.status_code == 400
    _assert_error(
        response.json(),
        code="VALIDATION_ERROR",
        message=REGISTER_VALIDATION_MESSAGE,
    )


def test_register_empty_username_returns_validation_error(
    register_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = register_client
    response = client.post(
        _REGISTER_PATH,
        json={"username": "  ", "password": "secret1"},
    )
    assert response.status_code == 400
    _assert_error(
        response.json(),
        code="VALIDATION_ERROR",
        message=REGISTER_VALIDATION_MESSAGE,
    )


def test_register_stores_bcrypt_hash_not_plaintext(
    register_client: tuple[TestClient, Path],
) -> None:
    client, db_path = register_client
    plain = "secret1"
    response = client.post(
        _REGISTER_PATH,
        json={"username": "hashuser", "password": plain},
    )
    assert response.status_code == 200
    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT username, password_hash FROM learners WHERE username = :u"),
                {"u": "hashuser"},
            ).one()
    finally:
        engine.dispose()
    assert row.username == "hashuser"
    assert row.password_hash != plain
    assert plain not in row.password_hash
    assert bcrypt.checkpw(plain.encode("utf-8"), row.password_hash.encode("utf-8"))
