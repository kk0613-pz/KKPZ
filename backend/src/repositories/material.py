"""资料仓储。"""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Material


class MaterialRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def list_by_goal(self, learning_goal_id: int) -> list[Material]:
        result = await self.db.execute(
            select(Material)
            .where(Material.learning_goal_id == learning_goal_id)
            .order_by(Material.id.asc())
        )
        return list(result.scalars().all())

    async def count_by_goal_and_type(self, learning_goal_id: int, material_type: str) -> int:
        result = await self.db.execute(
            select(func.count())
            .select_from(Material)
            .where(
                Material.learning_goal_id == learning_goal_id,
                Material.material_type == material_type,
            )
        )
        return int(result.scalar_one())

    async def create(
        self,
        *,
        learner_id: int,
        learning_goal_id: int,
        material_type: str,
        filename: str | None,
        storage_path: str | None,
        book_title: str | None,
        status: str = "submitted",
    ) -> Material:
        material = Material(
            learner_id=learner_id,
            learning_goal_id=learning_goal_id,
            material_type=material_type,
            filename=filename,
            storage_path=storage_path,
            book_title=book_title,
            status=status,
        )
        self.db.add(material)
        try:
            await self.db.flush()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError("无法创建资料") from exc
        await self.db.refresh(material)
        return material

    async def set_status(self, material: Material, status: str) -> Material:
        material.status = status
        await self.db.flush()
        await self.db.refresh(material)
        return material

    async def set_extracted_text(self, material: Material, extracted_text: str | None) -> Material:
        material.extracted_text = extracted_text
        await self.db.flush()
        await self.db.refresh(material)
        return material
