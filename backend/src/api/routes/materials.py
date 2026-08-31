"""资料资源路由。API-F003-02 文档上传、API-F003-03 书名。"""

from __future__ import annotations

from typing import Any

from fastapi import Depends, File, Form, UploadFile
from sqlalchemy.ext.asyncio import AsyncSession

from pycore.api import APIRouter
from src.api.deps import get_current_learner
from src.api.envelope import success_envelope
from src.db.models import Learner
from src.db.session import get_db
from src.models.material import BookMaterialCreate
from src.repositories.learning_goal import LearningGoalRepository
from src.repositories.material import MaterialRepository
from src.repositories.study_plan import StudyPlanRepository
from src.services.material import MaterialService, to_book_read, to_document_read

router = APIRouter(prefix="/api/materials", tags=["materials"])


def _material_service(db: AsyncSession) -> MaterialService:
    return MaterialService(
        MaterialRepository(db),
        LearningGoalRepository(db),
        StudyPlanRepository(db),
    )


@router.post("/documents")
async def upload_document(
    learning_goal_id: int = Form(...),  # noqa: B008
    file: UploadFile = File(...),  # noqa: B008
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    content = await file.read()
    service = _material_service(db)
    material = await service.add_document(
        learner_id=learner.id,
        learning_goal_id=learning_goal_id,
        filename=file.filename,
        content=content,
    )
    return success_envelope(to_document_read(material).model_dump(mode="json"))


@router.post("/books")
async def add_book_material(
    payload: BookMaterialCreate,
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _material_service(db)
    material = await service.add_book(
        learner_id=learner.id,
        learning_goal_id=payload.learning_goal_id,
        book_title=payload.book_title,
    )
    return success_envelope(to_book_read(material).model_dump(mode="json"))
