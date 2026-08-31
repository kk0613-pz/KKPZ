"""T-019 知识整理 API-F004-01～API-F004-05。使用临时 SQLite，禁止清空运行时业务库。"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session

from src.api.deps import UNAUTHORIZED_MESSAGE
from src.core.config import get_settings
from src.db.models import Base, KnowledgeItem
from src.db.session import get_db
from src.main import app
from src.plugins import get_plugin_registry
from src.services.knowledge_item import (
    ALL_FAILED_MESSAGE,
    BOOK_SOURCE_NOTE,
    FALLBACK_BOOK_SUMMARY,
    FALLBACK_DOC_TITLE,
    FALLBACK_INDUSTRY_TITLE,
    ITEM_FORBIDDEN_MESSAGE,
    KEEP_ONE_MESSAGE,
    NO_MATERIALS_MESSAGE,
    NO_SOURCE_INDUSTRY_MESSAGE,
    NOT_READY_MESSAGE,
    RETRY_EXHAUSTED_MESSAGE,
    set_fallback_scenario,
)

_REGISTER_PATH = "/api/learners"
_LOGIN_PATH = "/api/learners/login"
_GOALS_PATH = "/api/learning_goals"
_DOCUMENTS_PATH = "/api/materials/documents"
_BOOKS_PATH = "/api/materials/books"
_ORGANIZE_PATH = "/api/knowledge_items/organize"
_RETRY_PATH = "/api/knowledge_items/organize/retry"
_LIST_PATH = "/api/knowledge_items"
_CONFIRM_PATH = "/api/knowledge_items/confirm"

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
def organize_client(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> Iterator[tuple[TestClient, Path]]:
    db_path = tmp_path / "t019-organize.db"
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


def _create_goal_with_materials(client: TestClient, headers: dict[str, str]) -> dict[str, Any]:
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
    return data


def test_plugin_organize_knowledge_registered() -> None:
    registry = get_plugin_registry()
    assert registry.has("organize_knowledge")
    assert registry.has("generate_study_plan")
    assert registry.has("generate_daily_questions")


def test_organize_without_token_unauthorized(organize_client: tuple[TestClient, Path]) -> None:
    client, _db_path = organize_client
    response = client.post(_ORGANIZE_PATH, json={"learning_goal_id": 1})
    assert response.status_code == 401
    _assert_error(response.json(), code="UNAUTHORIZED", message=UNAUTHORIZED_MESSAGE)


def test_organize_without_materials_validation(
    organize_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = organize_client
    _learner, headers = _register_and_login(client)
    goal = client.post(
        _GOALS_PATH,
        json={"intent": "on_job", "job_title": _JOB, "desired_outcome": _OUTCOME},
        headers=headers,
    )
    assert goal.status_code == 200
    response = client.post(
        _ORGANIZE_PATH, json={"learning_goal_id": goal.json()["data"]["id"]}, headers=headers
    )
    assert response.status_code == 400
    _assert_error(response.json(), code="VALIDATION_ERROR", message=NO_MATERIALS_MESSAGE)


def test_fallback_ready_three_columns_and_confirm(
    organize_client: tuple[TestClient, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    def _boom(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("LLM_API_KEY 为空时不得创建 httpx 客户端")

    monkeypatch.setattr(httpx, "AsyncClient", _boom)
    client, db_path = organize_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal_with_materials(client, headers)

    organized = client.post(
        _ORGANIZE_PATH, json={"learning_goal_id": goal["id"]}, headers=headers
    )
    assert organized.status_code == 200
    body = organized.json()["data"]
    assert body["status"] == "ready"
    assert body["industry_channel_ok"] is True
    assert body["message"] is None
    assert "已整理完成" not in str(organized.json())
    items = body["items"]
    assert len(items) == 3
    by_type = {item["source_type"]: item for item in items}
    assert by_type["document"]["title"] == FALLBACK_DOC_TITLE
    assert by_type["book"]["source_note"] == BOOK_SOURCE_NOTE
    assert by_type["book"]["summary"] == FALLBACK_BOOK_SUMMARY
    assert "全书" not in by_type["book"]["summary"]
    assert by_type["industry"]["title"] == FALLBACK_INDUSTRY_TITLE
    assert by_type["industry"]["source_note"]

    listed = client.get(_LIST_PATH, params={"learning_goal_id": goal["id"]}, headers=headers)
    assert listed.status_code == 200
    listed_data = listed.json()["data"]
    assert "materials" not in listed_data
    assert listed_data["status"] == "ready"
    assert all(item.get("source_note") for item in listed_data["items"] if item["source_type"] == "industry")

    industry = by_type["industry"]
    excluded = client.patch(
        f"{_LIST_PATH}/{industry['id']}",
        json={"status": "excluded"},
        headers=headers,
    )
    assert excluded.status_code == 200
    assert excluded.json()["data"]["status"] == "excluded"

    confirm = client.post(
        _CONFIRM_PATH,
        json={
            "learning_goal_id": goal["id"],
            "included_item_ids": [by_type["document"]["id"], by_type["book"]["id"]],
        },
        headers=headers,
    )
    assert confirm.status_code == 200
    confirm_data = confirm.json()["data"]
    assert confirm_data == {
        "included_count": 2,
        "learning_goal_status": "confirmed",
        "can_generate_plan": True,
    }

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with engine.connect() as conn:
            statuses = {
                int(row[0]): str(row[1])
                for row in conn.execute(text("SELECT id, status FROM knowledge_items"))
            }
            goal_status = conn.execute(
                text("SELECT status FROM learning_goals WHERE id = :id"),
                {"id": goal["id"]},
            ).scalar_one()
    finally:
        engine.dispose()
    assert statuses[by_type["document"]["id"]] == "included"
    assert statuses[by_type["book"]["id"]] == "included"
    assert statuses[industry["id"]] == "excluded"
    assert goal_status == "confirmed"


def test_confirm_empty_and_all_failed(
    organize_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = organize_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal_with_materials(client, headers)

    empty = client.post(
        _CONFIRM_PATH,
        json={"learning_goal_id": goal["id"], "included_item_ids": []},
        headers=headers,
    )
    assert empty.status_code == 409
    _assert_error(empty.json(), code="CONFLICT", message=NOT_READY_MESSAGE)

    set_fallback_scenario("all_failed")
    organized = client.post(
        _ORGANIZE_PATH, json={"learning_goal_id": goal["id"]}, headers=headers
    )
    assert organized.status_code == 200
    data = organized.json()["data"]
    assert data["status"] == "all_failed"
    assert data["items"] == []
    assert data["industry_channel_ok"] is False
    assert data["message"] == ALL_FAILED_MESSAGE
    assert "已整理完成" not in data["message"]

    confirm = client.post(
        _CONFIRM_PATH,
        json={"learning_goal_id": goal["id"], "included_item_ids": [1]},
        headers=headers,
    )
    assert confirm.status_code == 409
    _assert_error(confirm.json(), code="CONFLICT", message=NOT_READY_MESSAGE)


def test_industry_failed_can_confirm_document_and_book(
    organize_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = organize_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal_with_materials(client, headers)
    set_fallback_scenario("industry_failed")
    organized = client.post(
        _ORGANIZE_PATH, json={"learning_goal_id": goal["id"]}, headers=headers
    )
    assert organized.status_code == 200
    data = organized.json()["data"]
    assert data["status"] == "industry_failed"
    assert data["industry_channel_ok"] is False
    types = {item["source_type"] for item in data["items"]}
    assert types == {"document", "book"}
    assert all(item["source_note"] for item in data["items"] if item["source_type"] == "industry")

    ids = [item["id"] for item in data["items"]]
    confirm = client.post(
        _CONFIRM_PATH,
        json={"learning_goal_id": goal["id"], "included_item_ids": ids},
        headers=headers,
    )
    assert confirm.status_code == 200
    assert confirm.json()["data"]["can_generate_plan"] is True


def test_retry_after_all_failed_then_exhaust(
    organize_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = organize_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal_with_materials(client, headers)
    set_fallback_scenario("all_failed")
    first = client.post(_ORGANIZE_PATH, json={"learning_goal_id": goal["id"]}, headers=headers)
    assert first.json()["data"]["status"] == "all_failed"

    set_fallback_scenario("ready")
    retried = client.post(_RETRY_PATH, json={"learning_goal_id": goal["id"]}, headers=headers)
    assert retried.status_code == 200
    assert retried.json()["data"]["status"] == "ready"
    assert len(retried.json()["data"]["items"]) == 3

    settings = get_settings()
    for _ in range(settings.organize_max_retries - 1):
        again = client.post(_RETRY_PATH, json={"learning_goal_id": goal["id"]}, headers=headers)
        assert again.status_code == 200

    exhausted = client.post(_RETRY_PATH, json={"learning_goal_id": goal["id"]}, headers=headers)
    assert exhausted.status_code == 409
    _assert_error(exhausted.json(), code="CONFLICT", message=RETRY_EXHAUSTED_MESSAGE)


def test_patch_foreign_item_forbidden(
    organize_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = organize_client
    _owner, owner_headers = _register_and_login(client, username="wangli")
    goal = _create_goal_with_materials(client, owner_headers)
    organized = client.post(
        _ORGANIZE_PATH, json={"learning_goal_id": goal["id"]}, headers=owner_headers
    )
    item_id = organized.json()["data"]["items"][0]["id"]

    _other, other_headers = _register_and_login(client, username="lisi", password="secret2")
    patched = client.patch(
        f"{_LIST_PATH}/{item_id}",
        json={"status": "excluded"},
        headers=other_headers,
    )
    assert patched.status_code == 403
    _assert_error(patched.json(), code="FORBIDDEN", message=ITEM_FORBIDDEN_MESSAGE)


def test_confirm_keep_none_after_organize(
    organize_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = organize_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal_with_materials(client, headers)
    organized = client.post(
        _ORGANIZE_PATH, json={"learning_goal_id": goal["id"]}, headers=headers
    )
    assert organized.status_code == 200
    confirm = client.post(
        _CONFIRM_PATH,
        json={"learning_goal_id": goal["id"], "included_item_ids": []},
        headers=headers,
    )
    assert confirm.status_code == 400
    _assert_error(confirm.json(), code="VALIDATION_ERROR", message=KEEP_ONE_MESSAGE)


def test_confirm_rejects_industry_without_source_note(
    organize_client: tuple[TestClient, Path],
) -> None:
    client, db_path = organize_client
    learner, headers = _register_and_login(client)
    goal = _create_goal_with_materials(client, headers)
    organized = client.post(
        _ORGANIZE_PATH, json={"learning_goal_id": goal["id"]}, headers=headers
    )
    assert organized.status_code == 200

    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    try:
        with Session(engine) as session:
            row = KnowledgeItem(
                learner_id=learner["id"],
                learning_goal_id=goal["id"],
                material_id=None,
                source_type="industry",
                title="无来源条目",
                summary="不应出现在列表",
                source_note=None,
                status="pending",
            )
            session.add(row)
            session.commit()
            session.refresh(row)
            bad_id = row.id
    finally:
        engine.dispose()

    listed = client.get(_LIST_PATH, params={"learning_goal_id": goal["id"]}, headers=headers)
    ids = {item["id"] for item in listed.json()["data"]["items"]}
    assert bad_id not in ids

    confirm = client.post(
        _CONFIRM_PATH,
        json={"learning_goal_id": goal["id"], "included_item_ids": [bad_id]},
        headers=headers,
    )
    assert confirm.status_code == 400
    _assert_error(confirm.json(), code="VALIDATION_ERROR", message=NO_SOURCE_INDUSTRY_MESSAGE)


def test_idempotent_organize_does_not_duplicate(
    organize_client: tuple[TestClient, Path],
) -> None:
    client, _db_path = organize_client
    _learner, headers = _register_and_login(client)
    goal = _create_goal_with_materials(client, headers)
    first = client.post(_ORGANIZE_PATH, json={"learning_goal_id": goal["id"]}, headers=headers)
    second = client.post(_ORGANIZE_PATH, json={"learning_goal_id": goal["id"]}, headers=headers)
    assert first.status_code == 200
    assert second.status_code == 200
    assert len(first.json()["data"]["items"]) == len(second.json()["data"]["items"]) == 3
    assert {item["id"] for item in first.json()["data"]["items"]} == {
        item["id"] for item in second.json()["data"]["items"]
    }
