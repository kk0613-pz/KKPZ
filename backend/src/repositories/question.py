"""题目仓储。"""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Question


class QuestionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_for_plan_day(self, plan_day_id: int) -> list[Question]:
        result = await self.db.execute(
            select(Question)
            .where(Question.plan_day_id == plan_day_id)
            .order_by(Question.usage.asc(), Question.order_index.asc())
        )
        return list(result.scalars().all())

    async def delete_for_plan_day(self, plan_day_id: int) -> None:
        await self.db.execute(delete(Question).where(Question.plan_day_id == plan_day_id))
        await self.db.flush()

    async def create(
        self,
        *,
        plan_day_id: int,
        knowledge_point_id: int,
        usage: str,
        order_index: int,
        question_type: str,
        stem: str,
        options_json: str,
        correct_answer_json: str,
        explanation: str,
    ) -> Question:
        question = Question(
            plan_day_id=plan_day_id,
            knowledge_point_id=knowledge_point_id,
            usage=usage,
            order_index=order_index,
            question_type=question_type,
            stem=stem,
            options_json=options_json,
            correct_answer_json=correct_answer_json,
            explanation=explanation,
        )
        self.db.add(question)
        try:
            await self.db.flush()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError("无法创建题目") from exc
        await self.db.refresh(question)
        return question
