"""计划日资源路由。API-F006-01～API-F006-03。出题走 PluginRegistry。"""

from __future__ import annotations

from typing import Any, cast

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from pycore.api import APIRouter
from src.api.deps import get_current_learner
from src.api.envelope import success_envelope
from src.db.models import Learner
from src.db.session import get_db
from src.plugins import get_plugin_registry
from src.repositories.knowledge_item import KnowledgeItemRepository
from src.repositories.knowledge_point import KnowledgePointRepository
from src.repositories.learning_goal import LearningGoalRepository
from src.repositories.plan_day import PlanDayRepository
from src.repositories.question import QuestionRepository
from src.repositories.study_plan import StudyPlanRepository
from src.services.question_generate import (
    QuestionConflictError,
    QuestionGenerateService,
    QuestionNotFoundError,
)
from src.services.study_plan import StudyPlanService

router = APIRouter(prefix="/api/plan_days", tags=["plan_days"])


def _plan_service(db: AsyncSession) -> StudyPlanService:
    return StudyPlanService(
        StudyPlanRepository(db),
        LearningGoalRepository(db),
        PlanDayRepository(db),
        KnowledgeItemRepository(db),
        KnowledgePointRepository(db),
    )


def _question_service(db: AsyncSession) -> QuestionGenerateService:
    return QuestionGenerateService(
        StudyPlanRepository(db),
        PlanDayRepository(db),
        KnowledgePointRepository(db),
        QuestionRepository(db),
        KnowledgeItemRepository(db),
    )


def _raise_from_plugin(error: str | None, error_code: object) -> None:
    message = error or "出题失败，请重试"
    if error_code == "CONFLICT":
        raise QuestionConflictError(message)
    if error_code == "NOT_FOUND":
        raise QuestionNotFoundError(message)
    raise QuestionConflictError(message)


async def _execute_generate(
    service: QuestionGenerateService,
    *,
    learner_id: int,
    is_retry: bool,
) -> dict[str, Any]:
    result = await get_plugin_registry().execute(
        "generate_daily_questions",
        service=service,
        learner_id=learner_id,
        is_retry=is_retry,
    )
    if not result:
        _raise_from_plugin(result.error, result.metadata.get("error_code"))
    data = result.data
    if not isinstance(data, dict):
        raise QuestionConflictError("出题失败，请重试")
    return cast(dict[str, Any], data)


@router.get("/today")
async def read_today_plan_day(
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _plan_service(db)
    status = await service.get_today_status(learner.id)
    return success_envelope(status.model_dump(mode="json"))


@router.post("/today/generate_questions")
async def generate_today_questions(
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _question_service(db)
    data = await _execute_generate(service, learner_id=learner.id, is_retry=False)
    return success_envelope(data)


@router.post("/today/generate_questions/retry")
async def retry_today_questions(
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _question_service(db)
    data = await _execute_generate(service, learner_id=learner.id, is_retry=True)
    return success_envelope(data)
