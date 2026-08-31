"""T-014 数据库骨架测试。使用临时 SQLite，禁止清空运行时业务库。"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import create_engine, inspect
from sqlalchemy.engine import Engine, Inspector

from src.core.config import get_settings, init_config
from src.db.models import Base
from src.db.session import resolve_database_path

EXPECTED_TABLES = {
    "learners",
    "learning_goals",
    "materials",
    "knowledge_items",
    "study_plans",
    "plan_days",
    "knowledge_points",
    "questions",
    "practice_sessions",
    "practice_answers",
    "exams",
    "exam_answers",
    "checkin_reports",
    "checkin_records",
}

_TESTS_DIR = Path(__file__).resolve().parent
_BACKEND_DIR = _TESTS_DIR.parent


def _temp_engine(tmp_path: Path) -> Engine:
    db_path = tmp_path / "t014-test.db"
    engine = create_engine(f"sqlite:///{db_path.as_posix()}", future=True)
    Base.metadata.create_all(engine)
    return engine


def _column_names(inspector: Inspector, table: str) -> set[str]:
    return {col["name"] for col in inspector.get_columns(table)}


def _unique_column_sets(inspector: Inspector, table: str) -> list[tuple[str, ...]]:
    sets: list[tuple[str, ...]] = []
    for constraint in inspector.get_unique_constraints(table):
        sets.append(tuple(str(name) for name in constraint["column_names"]))
    for index in inspector.get_indexes(table):
        if index.get("unique"):
            names = [str(name) for name in index["column_names"] if name is not None]
            sets.append(tuple(names))
    return sets


def test_create_all_on_temp_db_creates_expected_tables(tmp_path: Path) -> None:
    engine = _temp_engine(tmp_path)
    try:
        inspector = inspect(engine)
        tables = set(inspector.get_table_names())
        assert tables >= EXPECTED_TABLES
        assert (tmp_path / "t014-test.db").is_file()
    finally:
        engine.dispose()


def test_learning_goals_has_organize_retry_count(tmp_path: Path) -> None:
    engine = _temp_engine(tmp_path)
    try:
        inspector = inspect(engine)
        columns = _column_names(inspector, "learning_goals")
        assert "organize_retry_count" in columns
        assert "learner_id" in columns
        assert "intent" in columns
        assert "job_title" in columns
        assert "desired_outcome" in columns
    finally:
        engine.dispose()


def test_checkin_records_unique_learner_calendar_date(tmp_path: Path) -> None:
    engine = _temp_engine(tmp_path)
    try:
        inspector = inspect(engine)
        unique_sets = _unique_column_sets(inspector, "checkin_records")
        assert ("learner_id", "calendar_date") in unique_sets
    finally:
        engine.dispose()


def test_plan_days_unique_plan_calendar_date(tmp_path: Path) -> None:
    engine = _temp_engine(tmp_path)
    try:
        inspector = inspect(engine)
        unique_sets = _unique_column_sets(inspector, "plan_days")
        assert ("study_plan_id", "calendar_date") in unique_sets
        index_cols = [tuple(item["column_names"]) for item in inspector.get_indexes("plan_days")]
        assert ("learner_id", "calendar_date") in index_cols
    finally:
        engine.dispose()


def test_practice_session_and_report_plan_day_unique(tmp_path: Path) -> None:
    engine = _temp_engine(tmp_path)
    try:
        inspector = inspect(engine)
        session_uniques = _unique_column_sets(inspector, "practice_sessions")
        report_uniques = _unique_column_sets(inspector, "checkin_reports")
        assert ("plan_day_id",) in session_uniques
        assert ("plan_day_id",) in report_uniques
        answer_uniques = _unique_column_sets(inspector, "practice_answers")
        assert ("session_id", "question_id") in answer_uniques
    finally:
        engine.dispose()


def test_core_table_columns_match_data_model(tmp_path: Path) -> None:
    engine = _temp_engine(tmp_path)
    try:
        inspector = inspect(engine)
        assert {
            "id",
            "username",
            "password_hash",
            "display_name",
            "created_at",
        } <= _column_names(inspector, "learners")
        assert {
            "id",
            "learner_id",
            "learning_goal_id",
            "material_type",
            "filename",
            "storage_path",
            "book_title",
            "extracted_text",
            "status",
            "created_at",
        } <= _column_names(inspector, "materials")
        assert {
            "id",
            "plan_day_id",
            "knowledge_point_id",
            "usage",
            "order_index",
            "question_type",
            "stem",
            "options_json",
            "correct_answer_json",
            "explanation",
        } <= _column_names(inspector, "questions")
        assert "question_retry_count" in _column_names(inspector, "plan_days")
        assert "report_retry_count" in _column_names(inspector, "exams")
        assert "checkin_report_id" in _column_names(inspector, "checkin_records")
        assert "tomorrow_preview" in _column_names(inspector, "checkin_reports")
    finally:
        engine.dispose()


def test_database_path_resolves_under_backend() -> None:
    init_config()
    settings = get_settings()
    path = resolve_database_path(settings.database_path)
    assert path.is_absolute()
    assert path.name == "study-punch-agent.db"
    assert path.parent.name == "data"
    assert path.parent.parent == _BACKEND_DIR.resolve()
