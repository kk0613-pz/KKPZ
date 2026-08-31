"""资料服务。API-F003-02、API-F003-03。文档落盘 UPLOAD_DIR，不解析文本。"""

from __future__ import annotations

from pathlib import Path
from typing import Literal, cast
from uuid import uuid4

from pycore.core import get_logger
from src.core.config import get_settings
from src.core.storage import resolve_upload_dir
from src.db.models import Material
from src.models.material import BookMaterialRead, DocumentMaterialRead
from src.repositories.learning_goal import LearningGoalRepository
from src.repositories.material import MaterialRepository
from src.repositories.study_plan import StudyPlanRepository

logger = get_logger()

DOCUMENT_INVALID_MESSAGE = "该文件不能用于整理"
DOCUMENT_LIMIT_MESSAGE = "文档数量已达上限"
BOOK_VALIDATION_MESSAGE = "请填写书名"
BOOK_LIMIT_MESSAGE = "书名数量已达上限"
GOAL_NOT_FOUND_MESSAGE = "学习目标不存在"
GOAL_CONFLICT_MESSAGE = "请先放弃当前计划"
BYTES_PER_MB = 1024 * 1024
MaterialStatus = Literal["submitted", "organizing", "organized", "failed"]


class MaterialValidationError(ValueError):
    """资料参数不合格。"""


class MaterialConflictError(ValueError):
    """资料数量超限或与进行中计划冲突。"""


class MaterialNotFoundError(Exception):
    """学习目标不存在或不属于本人。"""


class MaterialService:
    def __init__(
        self,
        material_repo: MaterialRepository,
        goal_repo: LearningGoalRepository,
        plan_repo: StudyPlanRepository,
    ) -> None:
        self.material_repo = material_repo
        self.goal_repo = goal_repo
        self.plan_repo = plan_repo

    async def _require_own_goal(self, learner_id: int, learning_goal_id: int) -> None:
        goal = await self.goal_repo.get_by_id(learning_goal_id)
        if goal is None or goal.learner_id != learner_id:
            raise MaterialNotFoundError(GOAL_NOT_FOUND_MESSAGE)
        active = await self.plan_repo.get_active_for_learner(learner_id)
        if active is not None:
            raise MaterialConflictError(GOAL_CONFLICT_MESSAGE)

    async def add_document(
        self,
        *,
        learner_id: int,
        learning_goal_id: int,
        filename: str | None,
        content: bytes,
    ) -> Material:
        settings = get_settings()
        await self._require_own_goal(learner_id, learning_goal_id)

        safe_name = Path(filename or "").name.strip()
        extension = Path(safe_name).suffix.lower()
        allowed = {item.lower() for item in settings.doc_allowed_extensions}
        max_bytes = settings.doc_max_size_mb * BYTES_PER_MB
        if not safe_name or extension not in allowed or len(content) > max_bytes:
            raise MaterialValidationError(DOCUMENT_INVALID_MESSAGE)

        current_count = await self.material_repo.count_by_goal_and_type(
            learning_goal_id, "document"
        )
        if current_count >= settings.max_documents_per_goal:
            raise MaterialConflictError(DOCUMENT_LIMIT_MESSAGE)

        dest_dir = resolve_upload_dir() / str(learner_id) / str(learning_goal_id)
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / f"{uuid4().hex}{extension}"
        dest_path.write_bytes(content)

        material = await self.material_repo.create(
            learner_id=learner_id,
            learning_goal_id=learning_goal_id,
            material_type="document",
            filename=safe_name,
            storage_path=str(dest_path),
            book_title=None,
        )
        logger.info("文档资料已保存", material_id=material.id, learner_id=learner_id)
        return material

    async def add_book(self, *, learner_id: int, learning_goal_id: int, book_title: str) -> Material:
        settings = get_settings()
        await self._require_own_goal(learner_id, learning_goal_id)

        cleaned = book_title.strip()
        if not cleaned or len(cleaned) > settings.book_title_max_length:
            raise MaterialValidationError(BOOK_VALIDATION_MESSAGE)

        current_count = await self.material_repo.count_by_goal_and_type(learning_goal_id, "book")
        if current_count >= settings.max_book_titles_per_goal:
            raise MaterialConflictError(BOOK_LIMIT_MESSAGE)

        material = await self.material_repo.create(
            learner_id=learner_id,
            learning_goal_id=learning_goal_id,
            material_type="book",
            filename=None,
            storage_path=None,
            book_title=cleaned,
        )
        logger.info("书名资料已保存", material_id=material.id, learner_id=learner_id)
        return material


def to_document_read(material: Material) -> DocumentMaterialRead:
    status = _material_status(material.status)
    return DocumentMaterialRead(
        id=material.id,
        learning_goal_id=material.learning_goal_id,
        material_type="document",
        filename=material.filename or "",
        status=status,
        created_at=material.created_at,
    )


def to_book_read(material: Material) -> BookMaterialRead:
    status = _material_status(material.status)
    return BookMaterialRead(
        id=material.id,
        learning_goal_id=material.learning_goal_id,
        material_type="book",
        filename=None,
        book_title=material.book_title or "",
        status=status,
        created_at=material.created_at,
    )


def _material_status(raw: str) -> MaterialStatus:
    if raw in {"submitted", "organizing", "organized", "failed"}:
        return cast(MaterialStatus, raw)
    return "submitted"
