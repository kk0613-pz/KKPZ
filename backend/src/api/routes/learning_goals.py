"""学习目标资源路由。API-F003-01 创建、API-F003-05 当前目标。"""

from __future__ import annotations

from typing import Any

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from pycore.api import APIRouter
from src.api.deps import get_current_learner
from src.api.envelope import success_envelope
from src.db.models import Learner
from src.db.session import get_db
from src.models.learning_goal import LearningGoalCreate, LearningGoalRead
from src.repositories.learning_goal import LearningGoalRepository
from src.repositories.material import MaterialRepository
from src.repositories.study_plan import StudyPlanRepository
from src.services.learning_goal import LearningGoalService

router = APIRouter(prefix="/api/learning_goals", tags=["learning_goals"])


def _goal_service(db: AsyncSession) -> LearningGoalService:
    return LearningGoalService(
        LearningGoalRepository(db),
        MaterialRepository(db),
        StudyPlanRepository(db),
    )


@router.post("")
async def create_learning_goal(
    payload: LearningGoalCreate,
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _goal_service(db)
    goal = await service.create(
        learner.id,
        payload.intent,
        payload.job_title,
        payload.desired_outcome,
    )
    public = LearningGoalRead.model_validate(goal)
    return success_envelope(public.model_dump(mode="json"))


@router.get("/current")
async def read_current_learning_goal(
    learner: Learner = Depends(get_current_learner),  # noqa: B008
    db: AsyncSession = Depends(get_db),  # noqa: B008
) -> dict[str, Any]:
    service = _goal_service(db)
    current = await service.get_current(learner.id)
    return success_envelope(current.model_dump(mode="json"))
