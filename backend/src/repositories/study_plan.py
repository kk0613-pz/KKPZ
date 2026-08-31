"""学习计划仓储。"""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import StudyPlan


class StudyPlanRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, plan_id: int) -> StudyPlan | None:
        result = await self.db.execute(select(StudyPlan).where(StudyPlan.id == plan_id))
        return result.scalar_one_or_none()

    async def get_active_for_learner(self, learner_id: int) -> StudyPlan | None:
        result = await self.db.execute(
            select(StudyPlan).where(
                StudyPlan.learner_id == learner_id,
                StudyPlan.status == "active",
            )
        )
        return result.scalar_one_or_none()

    async def get_draft_for_learner(self, learner_id: int) -> StudyPlan | None:
        result = await self.db.execute(
            select(StudyPlan)
            .where(
                StudyPlan.learner_id == learner_id,
                StudyPlan.status == "draft",
            )
            .order_by(StudyPlan.id.desc())
        )
        return result.scalar_one_or_none()

    async def create(
        self,
        *,
        learner_id: int,
        learning_goal_id: int,
        total_days: int,
        daily_practice_count: int,
        daily_exam_count: int,
        status: str = "draft",
    ) -> StudyPlan:
        plan = StudyPlan(
            learner_id=learner_id,
            learning_goal_id=learning_goal_id,
            status=status,
            total_days=total_days,
            daily_practice_count=daily_practice_count,
            daily_exam_count=daily_exam_count,
        )
        self.db.add(plan)
        try:
            await self.db.flush()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError("无法创建学习计划") from exc
        await self.db.refresh(plan)
        return plan

    async def update_draft_counts(
        self,
        plan: StudyPlan,
        *,
        total_days: int,
        daily_practice_count: int,
        daily_exam_count: int,
    ) -> StudyPlan:
        plan.total_days = total_days
        plan.daily_practice_count = daily_practice_count
        plan.daily_exam_count = daily_exam_count
        await self.db.flush()
        await self.db.refresh(plan)
        return plan

    async def confirm_active(self, plan: StudyPlan, started_at: datetime) -> StudyPlan:
        plan.status = "active"
        plan.started_at = started_at
        await self.db.flush()
        await self.db.refresh(plan)
        return plan
