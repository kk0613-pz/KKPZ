"""知识条目资源路由。API-F004-01～API-F004-05。整理走 PluginRegistry。"""

from __future__ import annotations

from typing import Any, Literal, cast

from fastapi import Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from pycore.api import APIRouter
from src.api.deps import get_current_learner
from src.api.envelope import success_envelope
from src.db.models import Learner
from src.db.session import get_db
from src.models.knowledge_item import (
    KnowledgeConfirmRequest,
    KnowledgeConfirmResult,
    KnowledgeItemUpdate,
    KnowledgeOrganizeRequest,
)
from src.plugins import get_plugin_registry
from src.repositories.knowledge_item import KnowledgeItemRepository
from src.repositories.learning_goal import LearningGoalRepository
from src.repositories.material import MaterialRepository
from src.services.knowledge_item import (
    KnowledgeConflictError,
    KnowledgeNotFoundError,
    KnowledgeOrganizeService,
    KnowledgeValidationError,
)

router = APIRouter(prefix="/api/knowledge_items", tags=["knowledge_items"])


def _knowledge_service(db: AsyncSession) -> KnowledgeOrganizeService:
    return KnowledgeOrganizeService(
        KnowledgeItemRepository(db),
        MaterialRepository(db),
        LearningGoalRepository(db),
    )


def _raise_from_plugin(error: str | None, error_code: object) -> None:
    message = error or "整理失败"
    if error_code == "VALIDATION_ERROR":
        raise KnowledgeValidationError(message)
    if error_code == "CONFLICT":
        raise KnowledgeConflictError(message)
    if error_code == "NOT_FOUND":
        raise KnowledgeNotFoundError(message)
    raise KnowledgeConflictError(message)


async def _execute_organize(
    service: KnowledgeOrganizeService,
    *,
    learner_id: int,
    learning_goal_id: int,
    is_retry: bool,
) -> dict[str, Any]:
    result = await get_plugin_registry().execute(
        "organize_knowledge",
        service=service,
        learner_id=learner_id,
        learning_goal_id=learning_goal_id,
        is_retry=is_retry,
    )
    if not result:
        _raise_from_plugin(result.error, result.metadata.get("error_code"))
    data = result.data
    if not isinstance(data, dict):
        raise KnowledgeConflictError("整理失败")
    return cast(dict[str, Any], data)


@router.post("/organize")
async def organize_knowledge_items(
    payload: KnowledgeOrganizeRequest,
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _knowledge_service(db)
    data = await _execute_organize(
        service,
        learner_id=learner.id,
        learning_goal_id=payload.learning_goal_id,
        is_retry=False,
    )
    return success_envelope(data)


@router.post("/organize/retry")
async def retry_organize_knowledge_items(
    payload: KnowledgeOrganizeRequest,
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _knowledge_service(db)
    data = await _execute_organize(
        service,
        learner_id=learner.id,
        learning_goal_id=payload.learning_goal_id,
        is_retry=True,
    )
    return success_envelope(data)


@router.get("")
async def list_knowledge_items(
    learning_goal_id: int = Query(...),  # noqa: B008
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _knowledge_service(db)
    listed = await service.list_items(learner_id=learner.id, learning_goal_id=learning_goal_id)
    return success_envelope(listed.model_dump(mode="json"))


@router.patch("/{item_id}")
async def patch_knowledge_item(
    item_id: int,
    payload: KnowledgeItemUpdate,
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _knowledge_service(db)
    status = cast(Literal["pending", "excluded"], payload.status)
    updated = await service.patch_item(learner_id=learner.id, item_id=item_id, status=status)
    return success_envelope(updated.model_dump(mode="json"))


@router.post("/confirm")
async def confirm_knowledge_items(
    payload: KnowledgeConfirmRequest,
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _knowledge_service(db)
    confirmed: KnowledgeConfirmResult = await service.confirm(
        learner_id=learner.id,
        learning_goal_id=payload.learning_goal_id,
        included_item_ids=payload.included_item_ids,
    )
    return success_envelope(confirmed.model_dump(mode="json"))
