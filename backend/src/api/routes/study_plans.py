"""学习计划资源路由。API-F003-04 与 API-F005-01～API-F005-04。草案生成走 PluginRegistry。"""

from __future__ import annotations

from typing import Any, cast

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from pycore.api import APIRouter
from src.api.deps import get_current_learner
from src.api.envelope import success_envelope
from src.db.models import Learner
from src.db.session import get_db
from src.models.study_plan import (
    StudyPlanActiveRead,
    StudyPlanConfirmRequest,
    StudyPlanDraftCreate,
    StudyPlanDraftRead,
    StudyPlanDraftUpdate,
)
from src.plugins import get_plugin_registry
from src.repositories.knowledge_item import KnowledgeItemRepository
from src.repositories.learning_goal import LearningGoalRepository
from src.repositories.plan_day import PlanDayRepository
from src.repositories.study_plan import StudyPlanRepository
from src.services.study_plan import (
    StudyPlanConflictError,
    StudyPlanNotFoundError,
    StudyPlanService,
    StudyPlanValidationError,
)

router = APIRouter(prefix="/api/study_plans", tags=["study_plans"])


def _plan_service(db: AsyncSession) -> StudyPlanService:
    return StudyPlanService(
        StudyPlanRepository(db),
        LearningGoalRepository(db),
        PlanDayRepository(db),
        KnowledgeItemRepository(db),
    )


def _raise_from_plugin(error: str | None, error_code: object) -> None:
    message = error or "草案生成失败，请重试"
    if error_code == "VALIDATION_ERROR":
        raise StudyPlanValidationError(message)
    if error_code == "CONFLICT":
        raise StudyPlanConflictError(message)
    if error_code == "NOT_FOUND":
        raise StudyPlanNotFoundError(message)
    raise StudyPlanConflictError(message)


@router.get("/active")
async def read_active_study_plan(
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _plan_service(db)
    active = await service.get_active(learner.id)
    if active is None:
        return success_envelope(None)
    return success_envelope(active.model_dump(mode="json"))


@router.post("/draft")
async def create_study_plan_draft(
    payload: StudyPlanDraftCreate,
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _plan_service(db)
    result = await get_plugin_registry().execute(
        "generate_study_plan",
        service=service,
        learner_id=learner.id,
        learning_goal_id=payload.learning_goal_id,
    )
    if not result:
        _raise_from_plugin(result.error, result.metadata.get("error_code"))
    data = result.data
    if not isinstance(data, dict):
        raise StudyPlanConflictError("草案生成失败，请重试")
    return success_envelope(cast(dict[str, Any], data))


@router.get("/draft")
async def read_study_plan_draft(
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _plan_service(db)
    draft = await service.get_draft(learner.id)
    if draft is None:
        return success_envelope(None)
    return success_envelope(draft.model_dump(mode="json"))


@router.patch("/draft")
async def patch_study_plan_draft(
    payload: StudyPlanDraftUpdate,
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _plan_service(db)
    updated: StudyPlanDraftRead = await service.update_draft(
        learner.id,
        total_days=payload.total_days,
        daily_practice_count=payload.daily_practice_count,
        daily_exam_count=payload.daily_exam_count,
    )
    return success_envelope(updated.model_dump(mode="json"))


@router.post("/confirm")
async def confirm_study_plan(
    payload: StudyPlanConfirmRequest,
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _plan_service(db)
    confirmed: StudyPlanActiveRead = await service.confirm(
        learner.id, payload.study_plan_id
    )
    return success_envelope(confirmed.model_dump(mode="json"))
