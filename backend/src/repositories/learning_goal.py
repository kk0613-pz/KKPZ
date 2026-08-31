"""学习目标仓储。"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import LearningGoal


class LearningGoalRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, goal_id: int) -> LearningGoal | None:
        result = await self.db.execute(select(LearningGoal).where(LearningGoal.id == goal_id))
        return result.scalar_one_or_none()

    async def get_latest_for_learner(self, learner_id: int) -> LearningGoal | None:
        result = await self.db.execute(
            select(LearningGoal)
            .where(LearningGoal.learner_id == learner_id)
            .order_by(LearningGoal.id.desc())
            .limit(1)
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        *,
        learner_id: int,
        intent: str,
        job_title: str,
        desired_outcome: str,
        status: str = "draft",
    ) -> LearningGoal:
        goal = LearningGoal(
            learner_id=learner_id,
            intent=intent,
            job_title=job_title,
            desired_outcome=desired_outcome,
            status=status,
        )
        self.db.add(goal)
        try:
            await self.db.flush()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError("无法创建学习目标") from exc
        await self.db.refresh(goal)
        return goal

    async def increment_organize_retry(self, goal: LearningGoal) -> int:
        goal.organize_retry_count += 1
        await self.db.flush()
        await self.db.refresh(goal)
        return goal.organize_retry_count

    async def set_status(self, goal: LearningGoal, status: str) -> LearningGoal:
        goal.status = status
        await self.db.flush()
        await self.db.refresh(goal)
        return goal
