"""知识条目仓储。"""

from __future__ import annotations

from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import KnowledgeItem


class KnowledgeItemRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_id(self, item_id: int) -> KnowledgeItem | None:
        result = await self.db.execute(select(KnowledgeItem).where(KnowledgeItem.id == item_id))
        return result.scalar_one_or_none()

    async def list_by_goal(self, learning_goal_id: int) -> list[KnowledgeItem]:
        result = await self.db.execute(
            select(KnowledgeItem)
            .where(KnowledgeItem.learning_goal_id == learning_goal_id)
            .order_by(KnowledgeItem.id.asc())
        )
        return list(result.scalars().all())

    async def list_included_for_goal(
        self, learner_id: int, learning_goal_id: int
    ) -> list[KnowledgeItem]:
        result = await self.db.execute(
            select(KnowledgeItem)
            .where(
                KnowledgeItem.learner_id == learner_id,
                KnowledgeItem.learning_goal_id == learning_goal_id,
                KnowledgeItem.status == "included",
            )
            .order_by(KnowledgeItem.id.asc())
        )
        return list(result.scalars().all())

    async def delete_non_included_for_goal(self, learning_goal_id: int) -> None:
        await self.db.execute(
            delete(KnowledgeItem).where(
                KnowledgeItem.learning_goal_id == learning_goal_id,
                KnowledgeItem.status != "included",
            )
        )
        await self.db.flush()

    async def create(
        self,
        *,
        learner_id: int,
        learning_goal_id: int,
        material_id: int | None,
        source_type: str,
        title: str,
        summary: str,
        source_note: str | None,
        status: str = "pending",
    ) -> KnowledgeItem:
        item = KnowledgeItem(
            learner_id=learner_id,
            learning_goal_id=learning_goal_id,
            material_id=material_id,
            source_type=source_type,
            title=title,
            summary=summary,
            source_note=source_note,
            status=status,
        )
        self.db.add(item)
        try:
            await self.db.flush()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError("无法创建知识条目") from exc
        await self.db.refresh(item)
        return item
