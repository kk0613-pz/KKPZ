"""T-021 生成每日题目 API-F006-01～API-F006-03。使用临时 SQLite，禁止清空运行时业务库。"""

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
from src.services.question_generate import (
    CHECKED_IN_CONFLICT,
    NO_TODAY_PLAN_DAY,
    RETRY_EXHAUSTED,
    set_fallback_scenario,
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
_GENERATE_PATH = "/api/plan_days/today/generate_questions"
_RETRY_PATH = "/api/plan_days/today/generate_questions/retry"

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
def question_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, Path]]:
    db_path = tmp_path / "t021-questions.db"
    upload_dir = tmp_path / "uploads"
    upload_dir.mkdir()
    settings = get_settings()
    monkeypatch.setattr(settings, "upload_dir", str(upload_dir))
    monkeypatch.setattr(settings, "llm_api_key", "")
    set_fallback_scenario("ready")

    sync_engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    Base.metadata.create_all(sync_engine)
    sync_engine.dispose()

    override = _override_get_db(db_path)
    app.dependency_overrides[get_db] = override
    try:
        with TestClient(app) as client:
            yield client, db_path
    finally:
        set_fallback_scenario(None)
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


def _confirm_active_plan(client: TestClient, headers: dict[str, str]) -> dict[str, Any]:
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
    confirm_items = client.post(
        _CONFIRM_KNOWLEDGE_PATH,
        json={"learning_goal_id": data["id"], "included_item_ids": included_ids},
        headers=headers,
    )
    assert confirm_items.status_code == 200
    draft = client.post(_DRAFT_PATH, json={"learning_goal_id": data["id"]}, headers=headers)
    assert draft.status_code == 200
    plan_id = draft.json()["data"]["id"]
    confirmed = client.post(
        _CONFIRM_PLAN_PATH, json={"study_plan_id": plan_id}, headers=headers
    )
    assert confirmed.status_code == 200
    data["plan_id"] = plan_id
    data["included_item_ids"] = included_ids
    return data


def test_plugin_generate_daily_questions_registered() -> None:
    registry = get_plugin_registry()
    assert registry.has("generate_daily_questions")
    assert registry.has("generate_study_plan")
    assert registry.has("organize_knowledge")


def test_generate_without_token_unauthorized(
    question_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = question_client
    response = client.post(_GENERATE_PATH)
    assert response.status_code == 401
    _assert_error(response.json(), code="UNAUTHORIZED", message=UNAUTHORIZED_MESSAGE)


def test_generate_without_today_plan_day(
    question_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = question_client
    _learner, headers = _register_and_login(client)
    response = client.post(_GENERATE_PATH, headers=headers)
    assert response.status_code == 404
    _assert_error(response.json(), code="NOT_FOUND", message=NO_TODAY_PLAN_DAY)


def test_fallback_generate_ready_and_today_can_practice(
    question_client: tuple[TestClient, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    def _boom(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("LLM_API_KEY 为空时不得创建 httpx 客户端")

    monkeypatch.setattr(httpx, "AsyncClient", _boom)
    client, db_path = question_client
    _learner, headers = _register_and_login(client)
    _confirm_active_plan(client, headers)

    pending = client.get(_TODAY_PATH, headers=headers)
    assert pending.status_code == 200
    pending_body = pending.json()["data"]
    assert pending_body["question_status"] == "pending"
    assert pending_body["can_start_practice"] is False
    assert pending_body["can_retry_questions"] is False
    assert pending_body["plan_status"] == "checkinable"

    generated = client.post(_GENERATE_PATH, headers=headers)
    assert generated.status_code == 200
    body = generated.json()["data"]
    assert body["status"] == "ready"
    assert body["practice_ready_count"] == body["required_practice_count"]
    assert body["exam_ready_count"] == body["required_exam_count"]
    assert body["required_practice_count"] == 8
    assert body["required_exam_count"] == 5

    today = client.get(_TODAY_PATH, headers=headers)
    assert today.status_code == 200
    today_body = today.json()["data"]
    assert today_body["question_status"] == "ready"
    assert today_body["can_start_practice"] is True
    assert today_body["can_start_exam"] is False
    assert today_body["can_retry_questions"] is False
    assert today_body["job_title"] == _JOB
    assert today_body["knowledge_points"]

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            empty_answers = conn.execute(
                text(
                    "SELECT COUNT(*) FROM questions "
                    "WHERE correct_answer_json IN ('[]', '', 'null')"
                )
            ).scalar_one()
            practice_count = conn.execute(
                text(
                    "SELECT COUNT(*) FROM questions WHERE usage = 'practice'"
                )
            ).scalar_one()
            exam_count = conn.execute(
                text("SELECT COUNT(*) FROM questions WHERE usage = 'exam'")
            ).scalar_one()
            question_status = conn.execute(
                text("SELECT question_status FROM plan_days ORDER BY id LIMIT 1")
            ).scalar_one()
    finally:
        engine.dispose()
    assert empty_answers == 0
    assert practice_count == 8
    assert exam_count == 5
    assert question_status == "ready"


def test_no_answer_questions_not_shown_day_not_ready(
    question_client: tuple[TestClient, Path],
) -> None:
    client, db_path = question_client
    _learner, headers = _register_and_login(client)
    _confirm_active_plan(client, headers)
    set_fallback_scenario("no_answer")

    generated = client.post(_GENERATE_PATH, headers=headers)
    assert generated.status_code == 200
    body = generated.json()["data"]
    assert body["status"] == "failed"
    assert body["practice_ready_count"] == 0
    assert body["exam_ready_count"] == 0

    today = client.get(_TODAY_PATH, headers=headers)
    today_body = today.json()["data"]
    assert today_body["question_status"] == "failed"
    assert today_body["can_start_practice"] is False
    assert today_body["can_retry_questions"] is True

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            question_count = conn.execute(text("SELECT COUNT(*) FROM questions")).scalar_one()
    finally:
        engine.dispose()
    assert question_count == 0


def test_insufficient_questions_keep_day_unready(
    question_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = question_client
    _learner, headers = _register_and_login(client)
    _confirm_active_plan(client, headers)
    set_fallback_scenario("insufficient")

    generated = client.post(_GENERATE_PATH, headers=headers)
    assert generated.status_code == 200
    body = generated.json()["data"]
    assert body["status"] == "failed"
    assert body["practice_ready_count"] < body["required_practice_count"]

    today = client.get(_TODAY_PATH, headers=headers)
    assert today.json()["data"]["can_start_practice"] is False
    assert today.json()["data"]["can_retry_questions"] is True


def test_generate_failed_retry_then_ready(
    question_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = question_client
    _learner, headers = _register_and_login(client)
    _confirm_active_plan(client, headers)
    set_fallback_scenario("failed")

    generated = client.post(_GENERATE_PATH, headers=headers)
    assert generated.status_code == 200
    assert generated.json()["data"]["status"] == "failed"
    today_fail = client.get(_TODAY_PATH, headers=headers)
    assert today_fail.json()["data"]["can_start_practice"] is False
    assert today_fail.json()["data"]["can_retry_questions"] is True

    set_fallback_scenario("ready")
    retried = client.post(_RETRY_PATH, headers=headers)
    assert retried.status_code == 200
    assert retried.json()["data"]["status"] == "ready"

    today = client.get(_TODAY_PATH, headers=headers)
    assert today.json()["data"]["question_status"] == "ready"
    assert today.json()["data"]["can_start_practice"] is True
    assert today.json()["data"]["can_retry_questions"] is False


def test_retry_exhausted(
    question_client: tuple[TestClient, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "question_generation_max_retries", 1)
    client, _db_path = question_client
    _learner, headers = _register_and_login(client)
    _confirm_active_plan(client, headers)
    set_fallback_scenario("failed")

    generated = client.post(_GENERATE_PATH, headers=headers)
    assert generated.status_code == 200
    first_retry = client.post(_RETRY_PATH, headers=headers)
    assert first_retry.status_code == 200
    exhausted = client.post(_RETRY_PATH, headers=headers)
    assert exhausted.status_code == 409
    _assert_error(exhausted.json(), code="CONFLICT", message=RETRY_EXHAUSTED)


def test_checked_in_day_cannot_regenerate(
    question_client: tuple[TestClient, Path],
) -> None:
    client, db_path = question_client
    _learner, headers = _register_and_login(client)
    _confirm_active_plan(client, headers)
    generated = client.post(_GENERATE_PATH, headers=headers)
    assert generated.status_code == 200
    assert generated.json()["data"]["status"] == "ready"

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            conn.execute(text("UPDATE plan_days SET status = 'checked_in'"))
            conn.commit()
    finally:
        engine.dispose()

    again = client.post(_GENERATE_PATH, headers=headers)
    assert again.status_code == 409
    _assert_error(again.json(), code="CONFLICT", message=CHECKED_IN_CONFLICT)
    retry = client.post(_RETRY_PATH, headers=headers)
    assert retry.status_code == 409
    _assert_error(retry.json(), code="CONFLICT", message=CHECKED_IN_CONFLICT)
