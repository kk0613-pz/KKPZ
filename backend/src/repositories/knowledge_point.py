"""知识点仓储。"""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import KnowledgePoint


class KnowledgePointRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_for_plan_day(self, plan_day_id: int) -> list[KnowledgePoint]:
        result = await self.db.execute(
            select(KnowledgePoint)
            .where(KnowledgePoint.plan_day_id == plan_day_id)
            .order_by(KnowledgePoint.id.asc())
        )
        return list(result.scalars().all())

    async def delete_for_plan_day(self, plan_day_id: int) -> None:
        await self.db.execute(
            delete(KnowledgePoint).where(KnowledgePoint.plan_day_id == plan_day_id)
        )
        await self.db.flush()

    async def create(
        self,
        *,
        plan_day_id: int,
        title: str,
        knowledge_item_id: int | None = None,
        status: str = "examinable",
    ) -> KnowledgePoint:
        point = KnowledgePoint(
            plan_day_id=plan_day_id,
            knowledge_item_id=knowledge_item_id,
            title=title,
            status=status,
        )
        self.db.add(point)
        try:
            await self.db.flush()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError("无法创建知识点") from exc
        await self.db.refresh(point)
        return point
