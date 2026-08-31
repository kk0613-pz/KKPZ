"""计划日仓储。"""

from __future__ import annotations

from datetime import date

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import PlanDay, StudyPlan


class PlanDayRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_for_plan(self, study_plan_id: int) -> list[PlanDay]:
        result = await self.db.execute(
            select(PlanDay)
            .where(PlanDay.study_plan_id == study_plan_id)
            .order_by(PlanDay.day_index.asc())
        )
        return list(result.scalars().all())

    async def get_for_plan_and_date(
        self, study_plan_id: int, calendar_date: date
    ) -> PlanDay | None:
        result = await self.db.execute(
            select(PlanDay).where(
                PlanDay.study_plan_id == study_plan_id,
                PlanDay.calendar_date == calendar_date,
            )
        )
        return result.scalar_one_or_none()

    async def delete_for_plan(self, study_plan_id: int) -> None:
        await self.db.execute(delete(PlanDay).where(PlanDay.study_plan_id == study_plan_id))
        await self.db.flush()

    async def create(
        self,
        *,
        study_plan_id: int,
        learner_id: int,
        day_index: int,
        calendar_date: date,
        knowledge_scope: str,
        status: str = "not_started",
        question_status: str = "pending",
    ) -> PlanDay:
        day = PlanDay(
            study_plan_id=study_plan_id,
            learner_id=learner_id,
            day_index=day_index,
            calendar_date=calendar_date,
            knowledge_scope=knowledge_scope,
            status=status,
            question_status=question_status,
        )
        self.db.add(day)
        try:
            await self.db.flush()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError("无法创建计划日") from exc
        await self.db.refresh(day)
        return day

    async def get_active_today(self, learner_id: int, calendar_date: date) -> PlanDay | None:
        result = await self.db.execute(
            select(PlanDay)
            .join(StudyPlan, PlanDay.study_plan_id == StudyPlan.id)
            .where(
                PlanDay.learner_id == learner_id,
                PlanDay.calendar_date == calendar_date,
                StudyPlan.status == "active",
            )
        )
        return result.scalar_one_or_none()

    async def set_question_status(self, day: PlanDay, question_status: str) -> PlanDay:
        day.question_status = question_status
        await self.db.flush()
        await self.db.refresh(day)
        return day

    async def increment_question_retry(self, day: PlanDay) -> PlanDay:
        day.question_retry_count += 1
        await self.db.flush()
        await self.db.refresh(day)
        return day
