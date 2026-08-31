"""学习目标服务。API-F003-01、API-F003-05。"""

from __future__ import annotations

from typing import Literal, cast

from pycore.core import get_logger
from src.core.config import get_settings
from src.db.models import LearningGoal, Material
from src.models.learning_goal import LearningGoalRead, LearningGoalWithMaterials
from src.models.material import MaterialListItem
from src.repositories.learning_goal import LearningGoalRepository
from src.repositories.material import MaterialRepository
from src.repositories.study_plan import StudyPlanRepository

logger = get_logger()

GOAL_VALIDATION_MESSAGE = "请填写岗位目标"
GOAL_CONFLICT_MESSAGE = "请先放弃当前计划"
INTENTS = {"on_job", "career_switch"}


class GoalValidationError(ValueError):
    """岗位或期望不合格。"""


class GoalConflictError(ValueError):
    """已有进行中计划，不能新建目标。"""


class LearningGoalService:
    def __init__(
        self,
        goal_repo: LearningGoalRepository,
        material_repo: MaterialRepository,
        plan_repo: StudyPlanRepository,
    ) -> None:
        self.goal_repo = goal_repo
        self.material_repo = material_repo
        self.plan_repo = plan_repo

    async def create(self, learner_id: int, intent: str, job_title: str, desired_outcome: str) -> LearningGoal:
        settings = get_settings()
        cleaned_job = job_title.strip()
        cleaned_outcome = desired_outcome.strip()
        if (
            intent not in INTENTS
            or not cleaned_job
            or not cleaned_outcome
            or len(cleaned_job) > settings.job_title_max_length
            or len(cleaned_outcome) > settings.desired_outcome_max_length
        ):
            raise GoalValidationError(GOAL_VALIDATION_MESSAGE)

        active = await self.plan_repo.get_active_for_learner(learner_id)
        if active is not None:
            raise GoalConflictError(GOAL_CONFLICT_MESSAGE)

        goal = await self.goal_repo.create(
            learner_id=learner_id,
            intent=intent,
            job_title=cleaned_job,
            desired_outcome=cleaned_outcome,
        )
        logger.info("学习目标已创建", goal_id=goal.id, learner_id=learner_id)
        return goal

    async def get_current(self, learner_id: int) -> LearningGoalWithMaterials:
        goal = await self.goal_repo.get_latest_for_learner(learner_id)
        active = await self.plan_repo.get_active_for_learner(learner_id)
        if goal is None:
            return LearningGoalWithMaterials(goal=None, materials=[], can_start_organize=False)

        rows = await self.material_repo.list_by_goal(goal.id)
        materials = [_to_list_item(row) for row in rows]
        can_start = (
            bool(goal.job_title.strip())
            and bool(goal.desired_outcome.strip())
            and len(materials) > 0
            and active is None
        )
        return LearningGoalWithMaterials(
            goal=LearningGoalRead.model_validate(goal),
            materials=materials,
            can_start_organize=can_start,
        )


def _to_list_item(row: Material) -> MaterialListItem:
    material_type: Literal["document", "book"] = (
        "book" if row.material_type == "book" else "document"
    )
    allowed_status = {"submitted", "organizing", "organized", "failed"}
    status = cast(
        Literal["submitted", "organizing", "organized", "failed"],
        row.status if row.status in allowed_status else "submitted",
    )
    return MaterialListItem(
        id=row.id,
        learning_goal_id=row.learning_goal_id,
        material_type=material_type,
        filename=row.filename,
        book_title=row.book_title,
        status=status,
        created_at=row.created_at,
    )
