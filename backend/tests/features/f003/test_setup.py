"""T-018 学习目标与资料 API-F003-01～API-F003-05。使用临时 SQLite，禁止清空运行时业务库。"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from src.api.deps import UNAUTHORIZED_MESSAGE
from src.core.config import get_settings
from src.db.models import Base, StudyPlan
from src.db.session import get_db
from src.main import app
from src.services.learning_goal import GOAL_CONFLICT_MESSAGE, GOAL_VALIDATION_MESSAGE
from src.services.material import (
    BOOK_LIMIT_MESSAGE,
    BOOK_VALIDATION_MESSAGE,
    DOCUMENT_INVALID_MESSAGE,
    DOCUMENT_LIMIT_MESSAGE,
    GOAL_NOT_FOUND_MESSAGE,
)

_REGISTER_PATH = "/api/learners"
_LOGIN_PATH = "/api/learners/login"
_GOALS_PATH = "/api/learning_goals"
_CURRENT_PATH = "/api/learning_goals/current"
_DOCUMENTS_PATH = "/api/materials/documents"
_BOOKS_PATH = "/api/materials/books"
_ACTIVE_PATH = "/api/study_plans/active"

_JOB = "银行对公客户经理"
_OUTCOME = "能讲清贷前调查要点和近期对公信贷政策变化"
_BOOK = "商业银行风险管理"
_DOC_NAME = "对公客户经理岗位说明书.txt"
_DOC_BYTES = b"job-description-text"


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
def setup_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, Path, Path]]:
    db_path = tmp_path / "t018-setup.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    monkeypatch.setattr(get_settings(), "upload_dir", str(upload_dir))

    sync_engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    Base.metadata.create_all(sync_engine)
    sync_engine.dispose()

    override = _override_get_db(db_path)
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:
            yield client, db_path, upload_dir
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine = getattr(override, "test_engine", None)
        if engine is not None:
            engine.sync_engine.dispose()


def _assert_error(payload: object, *, code: str, message: str) -> None:
    assert payload == {"code": code, "message": message, "data": None}


def _register_and_login(
    client: TestClient, username: str = "wangli", password: str = "secret1"
) -> tuple[dict[str, Any], dict[str, str]]:
    registered = client.post(_REGISTER_PATH, json={"username": username, "password": password})
    assert registered.status_code == 200
    learner = registered.json()["data"]
    login = client.post(_LOGIN_PATH, json={"username": username, "password": password})
    assert login.status_code == 200
    token = login.json()["data"]["access_token"]
    return learner, {"Authorization": f"Bearer {token}"}


def _create_goal(client: TestClient, headers: dict[str, str]) -> dict[str, Any]:
    response = client.post(
        _GOALS_PATH,
        json={"intent": "on_job", "job_title": _JOB, "desired_outcome": _OUTCOME},
        headers=headers,
    )
    assert response.status_code == 200
    data = response.json()["data"]
    assert isinstance(data, dict)
    return data


def _insert_active_plan(db_path: Path, learner_id: int, goal_id: int) -> int:
    settings = get_settings()
    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with Session(engine) as session:
            plan = StudyPlan(
                learner_id=learner_id,
                learning_goal_id=goal_id,
                status="active",
                total_days=settings.plan_days_default,
                daily_practice_count=settings.practice_questions_default,
                daily_exam_count=settings.exam_questions_default,
                started_at=datetime.now(UTC),
            )
            session.add(plan)
            session.commit()
            session.refresh(plan)
            return plan.id
    finally:
        engine.dispose()


def test_create_goal_with_document_and_book_can_start_organize(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, db_path, upload_dir = setup_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal(client, headers)
    assert goal["intent"] == "on_job"
    assert goal["job_title"] == _JOB
    assert goal["desired_outcome"] == _OUTCOME
    assert goal["status"] == "draft"
    assert "organize_retry_count" not in goal

    upload = client.post(
        _DOCUMENTS_PATH,
        data={"learning_goal_id": str(goal["id"])},
        files={"file": (_DOC_NAME, _DOC_BYTES, "text/plain")},
        headers=headers,
    )
    assert upload.status_code == 200
    doc = upload.json()["data"]
    assert doc["material_type"] == "document"
    assert doc["filename"] == _DOC_NAME
    assert doc["status"] == "submitted"
    assert "book_title" not in doc

    book = client.post(
        _BOOKS_PATH,
        json={"learning_goal_id": goal["id"], "book_title": _BOOK},
        headers=headers,
    )
    assert book.status_code == 200
    book_data = book.json()["data"]
    assert book_data["material_type"] == "book"
    assert book_data["filename"] is None
    assert book_data["book_title"] == _BOOK

    current = client.get(_CURRENT_PATH, headers=headers)
    assert current.status_code == 200
    body = current.json()
    assert body["code"] == 200
    assert body["data"]["can_start_organize"] is True
    assert body["data"]["goal"]["id"] == goal["id"]
    materials = body["data"]["materials"]
    assert len(materials) == 2
    assert materials[0]["filename"] == _DOC_NAME
    assert materials[0]["book_title"] is None
    assert materials[1]["book_title"] == _BOOK
    assert materials[1]["filename"] is None

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT filename, storage_path FROM materials WHERE id = :id"),
                {"id": doc["id"]},
            ).one()
    finally:
        engine.dispose()
    stored = Path(row.storage_path)
    assert stored.is_file()
    assert stored.read_bytes() == _DOC_BYTES
    assert stored.resolve().is_relative_to(upload_dir.resolve())
    assert row.filename == _DOC_NAME


def test_goal_without_materials_cannot_start_organize(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, _db_path, _upload_dir = setup_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal(client, headers)
    current = client.get(_CURRENT_PATH, headers=headers)
    assert current.status_code == 200
    data = current.json()["data"]
    assert data["goal"]["id"] == goal["id"]
    assert data["materials"] == []
    assert data["can_start_organize"] is False


def test_active_plan_blocks_new_goal_and_keeps_existing_plan(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, db_path, _upload_dir = setup_client
    learner, headers = _register_and_login(client)
    goal = _create_goal(client, headers)
    plan_id = _insert_active_plan(db_path, learner["id"], goal["id"])

    active = client.get(_ACTIVE_PATH, headers=headers)
    assert active.status_code == 200
    active_data = active.json()["data"]
    assert active_data["id"] == plan_id
    assert active_data["status"] == "active"
    assert active_data["job_title"] == _JOB
    assert isinstance(active_data["started_at"], str)

    denied = client.post(
        _GOALS_PATH,
        json={"intent": "career_switch", "job_title": "产品经理", "desired_outcome": "能讲清需求"},
        headers=headers,
    )
    assert denied.status_code == 409
    _assert_error(denied.json(), code="CONFLICT", message=GOAL_CONFLICT_MESSAGE)

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            row = conn.execute(
                text("SELECT id, status FROM study_plans WHERE id = :id"),
                {"id": plan_id},
            ).one()
            count = conn.execute(text("SELECT COUNT(*) FROM study_plans")).scalar_one()
    finally:
        engine.dispose()
    assert row.id == plan_id
    assert row.status == "active"
    assert count == 1


def test_empty_job_title_returns_validation_error(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, _db_path, _upload_dir = setup_client
    _learner, headers = _register_and_login(client)
    response = client.post(
        _GOALS_PATH,
        json={"intent": "on_job", "job_title": "  ", "desired_outcome": _OUTCOME},
        headers=headers,
    )
    assert response.status_code == 400
    _assert_error(response.json(), code="VALIDATION_ERROR", message=GOAL_VALIDATION_MESSAGE)


def test_missing_goal_fields_returns_validation_error(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, _db_path, _upload_dir = setup_client
    _learner, headers = _register_and_login(client)
    response = client.post(_GOALS_PATH, json={"intent": "on_job"}, headers=headers)
    assert response.status_code == 400
    _assert_error(response.json(), code="VALIDATION_ERROR", message=GOAL_VALIDATION_MESSAGE)


def test_unsupported_document_extension_rejected(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, _db_path, _upload_dir = setup_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal(client, headers)
    response = client.post(
        _DOCUMENTS_PATH,
        data={"learning_goal_id": str(goal["id"])},
        files={"file": ("扫描件照片.jpg", b"not-a-doc", "image/jpeg")},
        headers=headers,
    )
    assert response.status_code == 400
    _assert_error(response.json(), code="VALIDATION_ERROR", message=DOCUMENT_INVALID_MESSAGE)


def test_empty_book_title_returns_validation_error(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, _db_path, _upload_dir = setup_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal(client, headers)
    response = client.post(
        _BOOKS_PATH,
        json={"learning_goal_id": goal["id"], "book_title": "  "},
        headers=headers,
    )
    assert response.status_code == 400
    _assert_error(response.json(), code="VALIDATION_ERROR", message=BOOK_VALIDATION_MESSAGE)


def test_upload_missing_goal_returns_not_found(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, _db_path, _upload_dir = setup_client
    _learner, headers = _register_and_login(client)
    response = client.post(
        _DOCUMENTS_PATH,
        data={"learning_goal_id": "99999"},
        files={"file": (_DOC_NAME, _DOC_BYTES, "text/plain")},
        headers=headers,
    )
    assert response.status_code == 404
    _assert_error(response.json(), code="NOT_FOUND", message=GOAL_NOT_FOUND_MESSAGE)


def test_document_limit_returns_conflict(
    setup_client: tuple[TestClient, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _db_path, _upload_dir = setup_client
    monkeypatch.setattr(get_settings(), "max_documents_per_goal", 1)
    _learner, headers = _register_and_login(client)
    goal = _create_goal(client, headers)
    first = client.post(
        _DOCUMENTS_PATH,
        data={"learning_goal_id": str(goal["id"])},
        files={"file": (_DOC_NAME, _DOC_BYTES, "text/plain")},
        headers=headers,
    )
    assert first.status_code == 200
    second = client.post(
        _DOCUMENTS_PATH,
        data={"learning_goal_id": str(goal["id"])},
        files={"file": ("第二份.txt", b"second", "text/plain")},
        headers=headers,
    )
    assert second.status_code == 409
    _assert_error(second.json(), code="CONFLICT", message=DOCUMENT_LIMIT_MESSAGE)


def test_book_limit_returns_conflict(
    setup_client: tuple[TestClient, Path, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    client, _db_path, _upload_dir = setup_client
    monkeypatch.setattr(get_settings(), "max_book_titles_per_goal", 1)
    _learner, headers = _register_and_login(client)
    goal = _create_goal(client, headers)
    first = client.post(
        _BOOKS_PATH,
        json={"learning_goal_id": goal["id"], "book_title": _BOOK},
        headers=headers,
    )
    assert first.status_code == 200
    second = client.post(
        _BOOKS_PATH,
        json={"learning_goal_id": goal["id"], "book_title": "另一本书"},
        headers=headers,
    )
    assert second.status_code == 409
    _assert_error(second.json(), code="CONFLICT", message=BOOK_LIMIT_MESSAGE)


def test_current_without_goal_and_active_without_plan(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, _db_path, _upload_dir = setup_client
    _learner, headers = _register_and_login(client)
    current = client.get(_CURRENT_PATH, headers=headers)
    assert current.status_code == 200
    assert current.json()["data"] == {
        "goal": None,
        "materials": [],
        "can_start_organize": False,
    }
    active = client.get(_ACTIVE_PATH, headers=headers)
    assert active.status_code == 200
    assert active.json()["code"] == 200
    assert active.json()["data"] is None


def test_protected_setup_routes_require_login(
    setup_client: tuple[TestClient, Path, Path],
) -> None:
    client, _db_path, _upload_dir = setup_client
    current = client.get(_CURRENT_PATH)
    assert current.status_code == 401
    _assert_error(current.json(), code="UNAUTHORIZED", message=UNAUTHORIZED_MESSAGE)
    active = client.get(_ACTIVE_PATH)
    assert active.status_code == 401
    _assert_error(active.json(), code="UNAUTHORIZED", message=UNAUTHORIZED_MESSAGE)
