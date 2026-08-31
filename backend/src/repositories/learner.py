"""学习者仓储。"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from src.db.models import Learner


class LearnerRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_username(self, username: str) -> Learner | None:
        result = await self.db.execute(select(Learner).where(Learner.username == username))
        return result.scalar_one_or_none()

    async def create(self, username: str, password_hash: str) -> Learner:
        learner = Learner(username=username, password_hash=password_hash)
        self.db.add(learner)
        try:
            await self.db.flush()
        except IntegrityError as exc:
            await self.db.rollback()
            raise ValueError("该账号已注册，请直接登录") from exc
        await self.db.refresh(learner)
        return learner
