"""T-020 确认学习计划 API-F005-01～API-F005-04。使用临时 SQLite，禁止清空运行时业务库。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from src.api.deps import UNAUTHORIZED_MESSAGE
from src.core.config import get_settings
from src.db.models import Base
from src.db.session import get_db
from src.main import app
from src.plugins import get_plugin_registry
from src.services.study_plan import (
    ACTIVE_CONFLICT,
    NO_INCLUDED_ITEMS,
    QUANTITY_OUT_OF_RANGE,
)

_REGISTER_PATH = "/api/learners"
_LOGIN_PATH = "/api/learners/login"
_GOALS_PATH = "/api/learning_goals"
_DOCUMENTS_PATH = "/api/materials/documents"
_BOOKS_PATH = "/api/materials/books"
_ORGANIZE_PATH = "/api/knowledge_items/organize"
_CONFIRM_KNOWLEDGE_PATH = "/api/knowledge_items/confirm"
_DRAFT_PATH = "/api/study_plans/draft"
_CONFIRM_PLAN_PATH = "/api/study_plans/confirm"
_TODAY_PATH = "/api/plan_days/today"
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
def plan_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, Path]]:
    db_path = tmp_path / "t020-plan.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))
    monkeypatch.setattr(settings, "llm_api_key", "")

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


def _create_goal_with_included_items(
    client: TestClient, headers: dict[str, str]
) -> dict[str, Any]:
    goal = client.post(
        _GOALS_PATH,
        json={"intent": "on_job", "job_title": _JOB, "desired_outcome": _OUTCOME},
        headers=headers,
    )
    assert goal.status_code == 200
    data = goal.json()["data"]
    assert isinstance(data, dict)
    upload = client.post(
        _DOCUMENTS_PATH,
        data={"learning_goal_id": str(data["id"])},
        files={"file": (_DOC_NAME, _DOC_BYTES, "text/plain")},
        headers=headers,
    )
    assert upload.status_code == 200
    book = client.post(
        _BOOKS_PATH,
        json={"learning_goal_id": data["id"], "book_title": _BOOK},
        headers=headers,
    )
    assert book.status_code == 200
    organized = client.post(
        _ORGANIZE_PATH, json={"learning_goal_id": data["id"]}, headers=headers
    )
    assert organized.status_code == 200
    items = organized.json()["data"]["items"]
    included_ids = [
        item["id"] for item in items if item["source_type"] in {"document", "book"}
    ]
    confirm = client.post(
        _CONFIRM_KNOWLEDGE_PATH,
        json={"learning_goal_id": data["id"], "included_item_ids": included_ids},
        headers=headers,
    )
    assert confirm.status_code == 200
    data["included_item_ids"] = included_ids
    return data


def test_plugin_generate_study_plan_registered() -> None:
    registry = get_plugin_registry()
    assert registry.has("organize_knowledge")
    assert registry.has("generate_study_plan")
    assert registry.has("generate_daily_questions")


def test_draft_without_token_unauthorized(plan_client: tuple[TestClient, Path]) -> None:
    client, _db_path = plan_client
    response = client.post(_DRAFT_PATH, json={"learning_goal_id": 1})
    assert response.status_code == 401
    _assert_error(response.json(), code="UNAUTHORIZED", message=UNAUTHORIZED_MESSAGE)


def test_draft_without_included_items(
    plan_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = plan_client
    _learner, headers = _register_and_login(client)
    goal = client.post(
        _GOALS_PATH,
        json={"intent": "on_job", "job_title": _JOB, "desired_outcome": _OUTCOME},
        headers=headers,
    )
    assert goal.status_code == 200
    response = client.post(
        _DRAFT_PATH, json={"learning_goal_id": goal.json()["data"]["id"]}, headers=headers
    )
    assert response.status_code == 400
    _assert_error(response.json(), code="VALIDATION_ERROR", message=NO_INCLUDED_ITEMS)


def test_fallback_draft_adjust_confirm_and_today_gate(
    plan_client: tuple[TestClient, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    def _boom(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("LLM_API_KEY 为空时不得创建 httpx 客户端")

    monkeypatch.setattr(httpx, "AsyncClient", _boom)
    client, db_path = plan_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal_with_included_items(client, headers)

    created = client.post(
        _DRAFT_PATH, json={"learning_goal_id": goal["id"]}, headers=headers
    )
    assert created.status_code == 200
    body = created.json()["data"]
    assert body["status"] == "draft"
    assert body["total_days"] == 14
    assert body["daily_practice_count"] == 8
    assert body["daily_exam_count"] == 5
    assert len(body["plan_days"]) == 14
    first = body["plan_days"][0]
    assert first["day_index"] == 1
    assert first["calendar_date"]
    assert first["knowledge_scope"]
    plan_id = body["id"]

    fetched = client.get(_DRAFT_PATH, headers=headers)
    assert fetched.status_code == 200
    assert fetched.json()["data"]["id"] == plan_id

    today_draft = client.get(_TODAY_PATH, headers=headers)
    assert today_draft.status_code == 200
    today_body = today_draft.json()["data"]
    assert today_body["can_start_practice"] is False
    assert today_body["can_start_exam"] is False
    assert today_body["plan_status"] == "not_started"

    bad_patch = client.patch(
        _DRAFT_PATH,
        json={"total_days": 14, "daily_practice_count": 4, "daily_exam_count": 5},
        headers=headers,
    )
    assert bad_patch.status_code == 400
    _assert_error(bad_patch.json(), code="VALIDATION_ERROR", message=QUANTITY_OUT_OF_RANGE)

    still_draft = client.get(_DRAFT_PATH, headers=headers)
    assert still_draft.json()["data"]["status"] == "draft"
    assert still_draft.json()["data"]["daily_practice_count"] == 8

    ok_patch = client.patch(
        _DRAFT_PATH,
        json={"total_days": 14, "daily_practice_count": 10, "daily_exam_count": 6},
        headers=headers,
    )
    assert ok_patch.status_code == 200
    assert ok_patch.json()["data"]["daily_practice_count"] == 10
    assert ok_patch.json()["data"]["daily_exam_count"] == 6

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            conn.execute(
                text(
                    "UPDATE study_plans SET daily_practice_count = 4 WHERE id = :id"
                ),
                {"id": plan_id},
            )
            conn.commit()
    finally:
        engine.dispose()

    blocked = client.post(
        _CONFIRM_PLAN_PATH, json={"study_plan_id": plan_id}, headers=headers
    )
    assert blocked.status_code == 400
    _assert_error(blocked.json(), code="VALIDATION_ERROR", message=QUANTITY_OUT_OF_RANGE)

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            status = conn.execute(
                text("SELECT status FROM study_plans WHERE id = :id"),
                {"id": plan_id},
            ).scalar_one()
            practice_sessions = conn.execute(
                text("SELECT COUNT(*) FROM practice_sessions")
            ).scalar_one()
            exams = conn.execute(text("SELECT COUNT(*) FROM exams")).scalar_one()
            checkins = conn.execute(
                text("SELECT COUNT(*) FROM checkin_records")
            ).scalar_one()
            conn.execute(
                text(
                    "UPDATE study_plans SET daily_practice_count = 10 WHERE id = :id"
                ),
                {"id": plan_id},
            )
            conn.commit()
    finally:
        engine.dispose()
    assert status == "draft"
    assert practice_sessions == 0
    assert exams == 0
    assert checkins == 0

    today_still_draft = client.get(_TODAY_PATH, headers=headers)
    assert today_still_draft.json()["data"]["can_start_practice"] is False
    assert today_still_draft.json()["data"]["can_start_exam"] is False

    confirmed = client.post(
        _CONFIRM_PLAN_PATH, json={"study_plan_id": plan_id}, headers=headers
    )
    assert confirmed.status_code == 200
    confirm_data = confirmed.json()["data"]
    assert confirm_data["id"] == plan_id
    assert confirm_data["status"] == "active"
    assert confirm_data["total_days"] == 14
    assert confirm_data["daily_practice_count"] == 10
    assert confirm_data["daily_exam_count"] == 6
    assert confirm_data["started_at"]
    assert "job_title" not in confirm_data
    assert "plan_days" not in confirm_data

    active = client.get(_ACTIVE_PATH, headers=headers)
    assert active.status_code == 200
    assert active.json()["data"]["id"] == plan_id
    assert active.json()["data"]["status"] == "active"
    assert active.json()["data"]["job_title"] == _JOB

    no_draft = client.get(_DRAFT_PATH, headers=headers)
    assert no_draft.status_code == 200
    assert no_draft.json()["data"] is None

    today_active = client.get(_TODAY_PATH, headers=headers)
    assert today_active.status_code == 200
    active_today = today_active.json()["data"]
    assert active_today["can_start_exam"] is False
    assert active_today["question_status"] == "pending"
    assert active_today["can_start_practice"] is False

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            plan_status = conn.execute(
                text("SELECT status FROM study_plans WHERE id = :id"),
                {"id": plan_id},
            ).scalar_one()
            day_count = conn.execute(
                text("SELECT COUNT(*) FROM plan_days WHERE study_plan_id = :id"),
                {"id": plan_id},
            ).scalar_one()
            day_status = conn.execute(
                text(
                    "SELECT DISTINCT status FROM plan_days WHERE study_plan_id = :id"
                ),
                {"id": plan_id},
            ).scalar_one()
            goal_status = conn.execute(
                text("SELECT status FROM learning_goals WHERE id = :id"),
                {"id": goal["id"]},
            ).scalar_one()
    finally:
        engine.dispose()
    assert plan_status == "active"
    assert day_count == 14
    assert day_status == "not_started"
    assert goal_status == "confirmed"


def test_confirm_conflicts_with_existing_active(
    plan_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = plan_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal_with_included_items(client, headers)
    created = client.post(
        _DRAFT_PATH, json={"learning_goal_id": goal["id"]}, headers=headers
    )
    assert created.status_code == 200
    plan_id = created.json()["data"]["id"]
    confirmed = client.post(
        _CONFIRM_PLAN_PATH, json={"study_plan_id": plan_id}, headers=headers
    )
    assert confirmed.status_code == 200

    again = client.post(
        _DRAFT_PATH, json={"learning_goal_id": goal["id"]}, headers=headers
    )
    assert again.status_code == 409
    _assert_error(again.json(), code="CONFLICT", message=ACTIVE_CONFLICT)

    confirm_again = client.post(
        _CONFIRM_PLAN_PATH, json={"study_plan_id": plan_id}, headers=headers
    )
    assert confirm_again.status_code == 409
    _assert_error(confirm_again.json(), code="CONFLICT", message=ACTIVE_CONFLICT)
